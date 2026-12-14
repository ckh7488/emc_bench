* M2.2a 01 LISN, current release into DUT capacitance
.param kh=0.99998240716 lh=497.36357218u cww=1.0p twr=0.45 tcself=0.6p
.param bavl=.8n bavr=1
.model D_BAV99_QR D(IS=3.2e-9 N=1.85 RS=1.6 CJO=0.6p VJ=0.7 M=0.33 TT=4.0n BV=128 IBV=50u EG=1.1 XTI=3)

.subckt BAV99_LIMITER rf_node gnd isense_p isense_n
* D13 wiring in LISN_MAIN: pin 1 (A1) = GND, pin 2 (K2) = GND, pin 3 (K1/A2) = RF_OUT
* Anti-parallel clamping diodes across RF_OUT to GND with SOT-23 lead L and trace R
Llead rf_node n_int {bavl}
Rlead n_int n_junc {bavr}
* Forward diode (clamps positive RF_OUT): pin 3 (A2) -> pin 2 (K2 = GND)
Dpos n_junc n_pos_ret D_BAV99_QR
* Reverse diode (clamps negative RF_OUT): pin 1 (A1 = GND) -> pin 3 (K1)
Dneg n_neg_ret n_junc D_BAV99_QR
* Combine both diode currents through sense nodes (isense_p -> isense_n -> gnd)
Rtie1 n_pos_ret isense_p 1m
Rtie2 n_neg_ret isense_p 1m
Rtie3 isense_n gnd 1m
.ends BAV99_LIMITER
.subckt TT1_KK81 p4 p5 p6 p3 p2 p1
* Mini-Circuits TT1-6-KK81+ Config. B:
* Primary: pin 4 (Dot), pin 5 (CT), pin 6; Secondary: pin 3 (Dot), pin 2 (CT), pin 1
R4 p4 i4 {twr/2}
Lpa i4 p5 {lh}
Lpb p5 i6 {lh}
R6 i6 p6 {twr/2}
R3 p3 i3 {twr/2}
Lsa i3 p2 {lh}
Lsb p2 i1 {lh}
R1 i1 p1 {twr/2}
Cww_a p4 p3 {cww/2}
Cww_b p6 p1 {cww/2}
Cself_p p4 p6 {tcself}
Cself_s p3 p1 {tcself}
Rcore p4 p6 10k
Rdc_p p5 0 1G
Rdc_s p2 0 1G
Kpa_pb Lpa Lpb {kh}
Kpa_sa Lpa Lsa {kh}
Kpa_sb Lpa Lsb {kh}
Kpb_sa Lpb Lsa {kh}
Kpb_sb Lpb Lsb {kh}
Ksa_sb Lsa Lsb {kh}
.ends TT1_KK81
* One 15 uH section. Core loss and saturation not modeled.
.subckt sec a b
Lsec a mid 15u
Rdc mid b .00286
Rdam a b 180
Cs a b 6.60p
.ends sec
.subckt air a b
Lair a mid 2.5u
Rdc mid b .018
Cs a b .517p
.ends air
* One side, from feedthrough output to EUT and RF pickup.
.subckt line f z e tap
Rbulk f b .02
Cbulk b 0 2.5u
Rdam f d 1.02
Cdam d 0 2.5u
Cfeed f 0 .4u
X1 f a1 sec
X2 a1 a2 sec
X3 a2 z sec
Ctv f z 4.3p
* Approximate knee only. Report excursions against the 37.8 V min breakdown separately.
Btv f z I=(max(v(f,z)-41.2,0)-max(v(z,f)-41.2,0))/5
X4 z a3 air
Rair z a3 1k
X5 a3 e air
Ctap e a4 100n
Rtap a4 tap 30
Rsh tap 0 39
.ends line
