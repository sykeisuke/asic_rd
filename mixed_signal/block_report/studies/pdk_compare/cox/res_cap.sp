* Poly resistor under one PDK commit (@TAG@): DC resistance and the substrate
* capacitance through fox_sub (the only ngspice model change f6eeac7d -> 792ef670).
* Node 1 driven (ac 1), node 2 held at 0 V by an ammeter, substrate at 0 V:
* C_sub = Im(i(vin) - i(vout)) / (2 pi f) at 1 MHz (|Z_C| >> R). The model splits
* fox_sub into two halves (c1 at terminal 1, c2 at terminal 2); terminal 2 is at
* 0 V here, so the figure is the driven half c1 = cj x (r_l/2) x r_w.
* Geometries are the ones the blocks draw: ppolyf_u_3k 1 x 20 um (vrlo_ref,
* ic_source), 1 x 64.98 um (midref_div), ppolyf_u 1 x 10.7324 um (bias_gen_s).
.include @PDK@/libs.tech/ngspice/design.ngspice
.lib @PDK@/libs.tech/ngspice/sm141064.ngspice typical
.lib @PDK@/libs.tech/ngspice/sm141064.ngspice res_typical
vin1 a1 0 dc 1 ac 1
vout1 b1 0 dc 0
xr1 a1 b1 0 ppolyf_u_3k r_width=1u r_length=20u
vin2 a2 0 dc 1 ac 1
vout2 b2 0 dc 0
xr2 a2 b2 0 ppolyf_u_3k r_width=1u r_length=64.98u
vin3 a3 0 dc 1 ac 1
vout3 b3 0 dc 0
xr3 a3 b3 0 ppolyf_u r_width=1u r_length=10.7324u
.control
op
let r1 = 1/abs(i(vout1))
let r2 = 1/abs(i(vout2))
let r3 = 1/abs(i(vout3))
echo RESULT r_ppolyf_u_3k_1x20_ohm $&r1
echo RESULT r_ppolyf_u_3k_1x64.98_ohm $&r2
echo RESULT r_ppolyf_u_1x10.73_ohm $&r3
ac lin 1 1meg 1meg
let c1 = abs(imag(i(vin1) - i(vout1)))/(2*pi*1e6)
let c2 = abs(imag(i(vin2) - i(vout2)))/(2*pi*1e6)
let c3 = abs(imag(i(vin3) - i(vout3)))/(2*pi*1e6)
echo RESULT csub_ppolyf_u_3k_1x20_F $&c1
echo RESULT csub_ppolyf_u_3k_1x64.98_F $&c2
echo RESULT csub_ppolyf_u_1x10.73_F $&c3
quit
.endc
.end
