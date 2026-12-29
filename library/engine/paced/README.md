# A budget learned from the time calls take

`paced ground adviser feed target` lets `adviser` say who goes and `feed` how much of each prompt, and cuts prompts further so that a call takes about `target` ms. It learns from the reported times how many tokens fit, never below 16. The first in line keeps the size that `feed` gave. A higher `target` reads prompts sooner and lets replies pause longer. Without reported times it cuts nothing.
