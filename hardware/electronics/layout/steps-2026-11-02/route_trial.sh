#!/bin/zsh
# BC-EYE: private routing trial on a finished board. Never touches the board it is given.
#
#   route_trial.sh BOARD.kicad_pcb OUT_DIR NAME MODE [ordering-direction ...]
#
# BOARD has its .kicad_pro, .kicad_dru and fp-lib-table beside it. Work goes to OUT_DIR/NAME.
# MODE: free   In2 is a routing layer everywhere, as the earlier harness (vip/vt.sh) ran it.
#       pour   same, but no track may enter the two In2 pours. Vias may.
# WIDTHS=1 in the environment routes the power nets at the .kicad_dru opt widths, not flat 0.1.
# NOANALOG=1 leaves the analog rule out, so digital nets may cross the analog section.
#
# Numbers: F.Cu + In2 + B.Cu, In1 plane, track 0.1, clearance 0.1, via 0.40/0.20, no escalation.
# The "analog" area and its rule copy the earlier trials: digital nets stay out, except the five
# test-pad nets (the verify round's "tpfree" list). The area forbids footprints only, because the
# old harness's copperpour flag would knock a hole in the real In2 pour.
# Reruns overwrite OUT_DIR/NAME. Removes nothing. Summarise with route_trial_sum.py.
setopt errexit nounset
B=$1; O=$2; N=$3; MODE=$4; shift 4
R=$O/$N; mkdir -p $R
ORD=("$@"); [[ ${#ORD} -gt 0 ]] || ORD=(inside_out-forward inside_out-backward mps-forward mps-backward original-forward original-backward)
PY=~/.kicad-mcp/addon-venv/bin/python
KRT=~/.kicad-mcp/KiCadRoutingTools
HERE=${0:A:h}
export PYTHONDONTWRITEBYTECODE=1
stem=${B%.kicad_pcb}; dir=${B:h}
cp "$B" $R/s.kicad_pcb; cp "$stem.kicad_pro" $R/s.kicad_pro; cp "$stem.kicad_dru" $R/s.kicad_dru; cp "$dir/fp-lib-table" $R/fp-lib-table

ANALOG="170,25.9 190.25,25.9 190.25,40 191.9,40 191.9,43 188.2,43 188.2,46.6 189.7,46.6 189.7,49.95 179.4,49.95 179.4,43 170,43"
NETS=(ADS_GPIO1 ADS_GPIO2 ADS_GPIO3 ADS_GPIO4 ADS_CLK_TP 3V3_MCU ADS_CLKSEL AVDD_P2V5 AVSS_N2V5 BIAS_ELECTRODE BIAS_INV BIAS_OUT
      BIAS_R1 BIAS_R2 CPOUT CP_FLY_N CP_FLY_P DVDD_ADS E_AF7 E_AF8 E_LOR_L E_LOR_R E_TP10 E_TP9 FBN_TOP FBP_BOT FBP_TOP FB_NEG FB_POS
      GND_EEG GND_MAIN IN1N IN1P IN2N IN2P IN3N IN3P IN4N IN4P IN5N IN5P IN6N IN6P IN7N IN7P PGOOD REF_BUS USB_DN USB_DP V5
      VCAP1 VCAP2 VCAP3 VCAP4 VREFP)
cond=""; for n in $NETS; do cond="$cond${cond:+ || }A.NetName == '$n'"; done

cd $KRT
$PY py_router/add_rule_area.py $R/s.kicad_pcb $R/a.kicad_pcb --name analog --polygon ${=ANALOG} --layers F.Cu In2.Cu B.Cu --forbid footprints > $R/area.log 2>&1
if [[ $MODE == pour ]]; then
  cp $R/a.kicad_pcb $R/a1.kicad_pcb
  $PY py_router/add_rule_area.py $R/a1.kicad_pcb $R/a2.kicad_pcb --name in2_west --polygon 169,25.6 180.4,25.6 180.4,47.6 169,47.6 --layers In2.Cu --forbid tracks >> $R/area.log 2>&1
  $PY py_router/add_rule_area.py $R/a2.kicad_pcb $R/a.kicad_pcb --name in2_ads --polygon 194,30.7 206.5,30.7 206.5,39 194,39 --layers In2.Cu --forbid tracks >> $R/area.log 2>&1
fi
cp $R/s.kicad_pro $R/a.kicad_pro
# After add_rule_area.py: it copies the input's .kicad_dru over the output's.
if [[ ${NOANALOG:-0} == 1 ]]; then cp $R/s.kicad_dru $R/a.kicad_dru; else
{ cat $R/s.kicad_dru; print; print '(rule "analog_nodigital"'; print '	(constraint disallow track via)'; print "	(condition \"A.intersectsArea('analog') && !($cond)\"))"; } > $R/a.kicad_dru
fi
EXTRA=()
if [[ ${WIDTHS:-0} == 1 ]]; then
  EXTRA=(--power-nets VBUS_RAW VBUS VACT V5 3V3_MCU AVDD_P2V5 AVSS_N2V5 DVDD_ADS VREFP --power-nets-widths 0.8 1.0 0.5 0.3 0.25 0.25 0.25 0.2 0.2)
fi
for t in $ORD; do
  o=${t%-*}; d=${t##*-}; Q=$R/$t; mkdir -p $Q
  cp $R/a.kicad_pcb $Q/c.kicad_pcb; cp $R/a.kicad_pro $Q/c.kicad_pro; cp $R/a.kicad_dru $Q/c.kicad_dru; cp $R/fp-lib-table $Q/
  ( $PY py_router/route.py $Q/c.kicad_pcb $Q/out.kicad_pcb --nets "*" --track-width 0.1 --clearance 0.1 --via-size 0.4 --via-drill 0.2 \
      --no-fix-drc-settings --layers F.Cu In2.Cu B.Cu --grid-step 0.05 --ordering $o --direction $d --escalation off $EXTRA > $Q/route.log 2>&1
    echo "exit $?" > $Q/done; cp $R/a.kicad_pro $Q/out.kicad_pro; cp $R/a.kicad_dru $Q/out.kicad_dru; cp $R/fp-lib-table $Q/ ) &
done
wait
echo finished > $R/done
