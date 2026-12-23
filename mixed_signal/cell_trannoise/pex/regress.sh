#!/bin/bash
# Regression of the CT_HOME / CT_CMP hooks (pex/run.sh): with both unset the
# translation and the decks must be byte-identical to what the cached
# cell-trannoise record was simulated from, so that cache stays valid.
# Prints PASS / FAIL lines only. Run in the container.
S=/foss/designs/mixed_signal/cell_trannoise
cd "$S" || exit 1
unset CT_HOME CT_CMP
export PYTHONPATH="/foss/tools/vacask/lib/vacask/python:${PYTHONPATH:-}"
t=$(mktemp -d)
st=0
for f in drawn all; do
    nf=1; [ "$f" = drawn ] && nf=0
    CT_NF1=$nf python3 ct_netlist.py > "$t/net_$f.inc" 2>/dev/null
    if cmp -s "$t/net_$f.inc" "work/net_$f.inc"; then echo "PASS: regress: net_$f.inc identical"
    else echo "FAIL: regress: net_$f.inc differs"; st=1; fi
done
for g in ramp cmp ff sw; do
    others=$(for x in ramp cmp ff sw; do [ "$x" = "$g" ] || printf '%s ' "$x"; done)
    CT_NF1=1 python3 ct_netlist.py $others > "$t/net_only_$g.inc" 2>/dev/null
    cmp -s "$t/net_only_$g.inc" "work/net_only_$g.inc" || { echo "FAIL: regress: net_only_$g.inc differs"; st=1; }
done
[ $st = 0 ] && echo "PASS: regress: net_only_{ramp,cmp,ff,sw}.inc identical"
# one cached noisy run: regenerate its deck from its own parameters
d=work/n_c16/s0
key=$d/tn.sim; [ -f "$d/tn.key" ] && key=$d/tn.key
seed=$(grep -o 'noiseseed=[0-9]*' "$key" | cut -d= -f2)
python3 ct_bench.py vacask "$t/tn.sim" "$S/work/net_all.inc" --seed "$seed" --fmax 2e9 --reltol 1e-6 \
    $(cat "$d/params.txt") > /dev/null 2>&1
if cmp -s "$t/tn.sim" "$key"; then echo "PASS: regress: n_c16/s0 deck identical"
else echo "FAIL: regress: n_c16/s0 deck differs"; st=1; fi
python3 ct_bench.py ngspice "$t/tb.spice" POS=16.5 NREC=4 > /dev/null 2>&1
grep -q "^\.include /foss/designs/mixed_signal/Analog_top/analog_top.spice$" "$t/tb.spice" \
    && echo "PASS: regress: ngspice bench includes the macro as before" \
    || { echo "FAIL: regress: ngspice bench include changed"; st=1; }
rm -rf "$t"
exit $st
