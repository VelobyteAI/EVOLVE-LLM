# Smaller pieces deep in a text

`roofline_chunk_picker bud chk blk res hit ctx cut dup` is `lpm_chunk_picker` with smaller pieces for long texts: half once `ctx` tokens of the text are computed, a quarter from twice that, since each token costs more there. A lower `ctx` cuts sooner, so calls stay even and long prompts take more of them. 0 turns it off. It counts tokens and measures no time.
