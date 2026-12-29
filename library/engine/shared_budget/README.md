# One budget for the whole call

`shared_budget tokens` limits what a call reads in all. The first request and replies with one token to read always go whole and come off `tokens`; what is left goes to the prompts in order, so the front one may take it all and the last piece can be tiny. Raising it reads prompts in fewer calls, but makes calls with replies longer. Asked for the first request alone, it never cuts, whatever the number.
