# Waves with a token budget

`cache_wave_adviser decode_waves token_budget short_cut warm_min` lets long prompts go only in one call after every `decode_waves`, even if no reply runs. Long means over `short_cut` tokens to compute; with `warm_min` stored any call will do. With all tokens of the call before them they must fit `token_budget` whole. The first in line always goes. With less than `warm_min` stored, one sits out beside one alike.
