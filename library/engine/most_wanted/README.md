# What nobody waits for goes out first

`most_wanted` keeps the text that shares the longest opening with a waiting question; among equals the one unused for longest goes out. It protects what is about to be read, but length and uses don't count. A store that doesn't see the waiting questions, such as `shelved`, always says 0 for that, and then it is `least_recent` with times told apart a little less finely.
