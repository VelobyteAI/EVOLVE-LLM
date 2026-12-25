# Let others reach the server

The server has no keys and no TLS, and sets no time limit for a client who has not finished asking: 512 clients who send half a request keep everybody else out. A proxy in front takes care of all three. It takes the request in whole before it passes it on, and asks for the key first.

## Which address

By default the server listens on 127.0.0.1, so the proxy has to run on the same machine. If it runs on another one, or the server runs in a container, put `"address": "0.0.0.0"` into the run configuration, or the one address that the proxy uses. Then see to it that only the proxy gets there, with a firewall or a network of its own. Whoever reaches the server directly needs no key.

## nginx

Put your own keys, name and certificate in, and save this as `/etc/nginx/conf.d/llm.conf`:

```nginx
map_hash_bucket_size 256;
map $http_authorization $known {
    default 0;
    "Bearer first-key" 1;
    "Bearer second-key" 1;
}
limit_conn_zone $binary_remote_addr zone=clients:10m;

server {
    listen 443 ssl;
    server_name llm.example.com;
    ssl_certificate /etc/nginx/llm.crt;
    ssl_certificate_key /etc/nginx/llm.key;
    default_type application/json;
    limit_conn clients 64;

    location = /health {
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Host localhost;
    }

    location /v1/ {
        if ($known = 0) {
            return 401 '{"error":{"message":"this server needs a key","type":"invalid_request_error","param":null,"code":"invalid_api_key"}}';
        }
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Host localhost;
        proxy_buffering off;
        proxy_read_timeout 1h;
    }
}
```

A client then uses `https://llm.example.com/v1` as its address and one of the keys as its API key. `/health` needs none.

| Without the line | What happens |
| --- | --- |
| `proxy_http_version` | nginx before 1.29.7 speaks HTTP/1.0, and every request gets status 404 |
| `proxy_set_header` | With an underscore in the name of an `upstream`, every chat request gets status 400 |
| `proxy_buffering` | A stream comes late and in lumps |
| `proxy_read_timeout` | A client gets status 504 if nothing comes for a minute, as when it waits for its turn or for a long reply that isn't streamed |
| `map_hash_bucket_size` | nginx does not start if a key is longer than 36 characters or a little more |
| `limit_conn` | One address can take all places. Raise the number if many people share an address |

`limit_conn` also bounds how many costly requests one address has open at once, such as long prompts or deeply nested schemas. The server reads all requests in one thread, so a client that sends many of them together can hold up the replies of others. To bound how many a client sends in a second, nginx has [`limit_req`](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html).

A request larger than 1 MB is refused by nginx unless `client_max_body_size` says otherwise, and one larger than `request` in the run configuration by the server. nginx writes a line for each request into its access log, which the server does not.

[What the server refuses for its form](framework/first/README.md#requests-that-are-refused-for-their-form) is no trouble behind these lines, except for its limits. A client that leaves is noticed through nginx, too.

## Pages in a browser

A page from another address may call the server only if the proxy says so. Name the page's address, and put this into `location /v1/` before the line that asks for the key, since a browser asks first and sends no key with that:

```nginx
        add_header Access-Control-Allow-Origin https://chat.example.com always;
        add_header Access-Control-Allow-Headers "Authorization, Content-Type" always;
        if ($request_method = OPTIONS) {
            return 204;
        }
```

A key in a page is known to everybody who opens it.

## Kubernetes

* **While the model loads,** which takes minutes, `/health` does not answer. Give the container a `startupProbe` with enough patience, or a `livenessProbe` ends it before it is ready.
* **Use `/health` for every probe.** Examples for other servers use `/health_generate`, which this one does not have, so the container would never count as ready.
* **When a container is stopped,** the server finishes the replies under way. Kubernetes ends it by force after 30 seconds, unless `terminationGracePeriodSeconds` gives it as long as your longest reply takes, and a minute more for clients who do not finish.
* **`address`** has to be `0.0.0.0`.

```yaml
terminationGracePeriodSeconds: 660
containers:
  - name: llm
    startupProbe:
      httpGet: {path: /health, port: 8080}
      periodSeconds: 10
      failureThreshold: 90
    readinessProbe:
      httpGet: {path: /health, port: 8080}
    livenessProbe:
      httpGet: {path: /health, port: 8080}
      periodSeconds: 10
      timeoutSeconds: 5
```

This has not been tried on a cluster. The nginx configuration has, with nginx 1.24.0 and 1.29.7.
