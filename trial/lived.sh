# Sourced by the card scripts. process.so starts a dead callable anew and asks again, so right replies don't show that it lived.
# lived ERR: says yes if no start but the first is in the server's stderr ERR; else prints what it says and what came before.
lived() {
    [[ -s $1 ]] || { echo "  NOBODY KNOWS WHETHER THE CALLABLE LIVED: $1 is empty or missing"; return 1; }
    ! grep -qE ': (ended|replaced) \(' "$1" || {
        echo "  THE CALLABLE DID NOT LIVE THROUGH IT, $(grep -cE ': (ended|replaced) \(' "$1") times:"
        grep -E ': (ended|replaced) \(' "$1" | cut -c1-300 | head -n 5
        sed -E '/: (ended|replaced) \(/q' "$1" | grep -vE 'INFO|WARNING' | tail -n 25 | cut -c1-300
        return 1
    }
}
