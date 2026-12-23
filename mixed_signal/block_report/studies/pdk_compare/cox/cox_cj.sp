* coxtest re-run: is cox honoured as cj on an ngspice C model?  C = cj * l * w
* (the fox_sub change of ADR 0028: old 'cox=8.85e-05', new 'cj=8.85e-05')
* expected 8.85e-5 F/m^2 x 100 um^2 = 8.85 fF for each; a third model with no
* area coefficient shows what an ignored parameter would give.
.include @PDK@/libs.tech/ngspice/design.ngspice
.lib @PDK@/libs.tech/ngspice/sm141064.ngspice typical
.model mcox c cox=8.85e-05
.model mcj  c cj=8.85e-05
.model mnone c
v1 a 0 dc 0 ac 1
v2 b 0 dc 0 ac 1
v3 d 0 dc 0 ac 1
c1 a 0 mcox l=10u w=10u
c2 b 0 mcj  l=10u w=10u
c3 d 0 mnone l=10u w=10u
.control
ac lin 1 1meg 1meg
let ccox = abs(imag(i(v1)))/(2*pi*1e6)
let ccj = abs(imag(i(v2)))/(2*pi*1e6)
let cnone = abs(imag(i(v3)))/(2*pi*1e6)
echo RESULT c_cox_F $&ccox
echo RESULT c_cj_F $&ccj
echo RESULT c_nomodelcoef_F $&cnone
quit
.endc
.end
