# Bad answers count as failed

`refuse_passes room back` checks the answers of the first port before `back` sees them: if tokens are missing, or one isn't below the vocabulary, the whole call counts as failed and `back` doesn't ask again. So one failed entry fails all the others in its call. It goes by the size of the last call sent, so `back` should keep only one out; of `room` it reads only the vocabulary.
