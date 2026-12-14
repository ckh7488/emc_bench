// ISN R1.1 fit model in mm. Board left-top origin, KiCad Y negated.
// The cap and washer are purchased parts. Do not use this envelope as a fabrication drawing.
pairs=4;
show_cap=true;
shield_mode=false;
$fn=52;
mid=pairs==2?36:54;
W=mid+72;
H=213;
module block(x,y,z,w,d,h){translate([x,-y-d,z])cube([w,d,h]);}
module hole(x,y,z,d,h){translate([x,-y,z])cylinder(h=h,d=d);}
module washer(outer,inner,h) {
 difference() {
  cylinder(h=h,d=outer);
  translate([0,0,-0.1])cylinder(h=h+0.2,d=inner);
 }
}
module selector(){
 // Conservative body envelope. Lever model shows the two end positions.
 sx=mid+53;
 color("#233840")block(sx-8.75,31.395,0,17.5,13.21,11.5);
 translate([sx,-38,11.5]){
  color("silver")cylinder(d=6.35,h=8.9);
  color("silver")translate([0,0,7])rotate([shield_mode ? 12.5 : -12.5,0,0])cylinder(d=2.8,h=12.4);
  // Representative supplied nuts. Only the 1.6 mm nylon disc holds the cap.
  color("#919da5")cylinder(d=9.2,h=2,$fn=6);
  color("#eee3bd")translate([0,0,2])washer(18,6.4,1.6);
  color("#919da5")translate([0,0,3.6])cylinder(d=9.2,h=2.5,$fn=6);
  // VC-687-16. Show the lip expanded around the washer, without modelling grip force.
  if(show_cap)color([0.17,0.26,0.30,0.55])translate([0,0,1.8])difference(){
   union(){
    cylinder(h=2,d=21.12);
    translate([0,0,1.99])cylinder(h=2.01,d1=21.12,d2=20.57);
    translate([0,0,3.99])cylinder(h=22.97,d=20.57);
   }
   translate([0,0,-0.1])cylinder(h=2.1,d=18);
   translate([0,0,1.99])cylinder(h=2.01,d1=18,d2=17.45);
   translate([0,0,3.99])cylinder(h=21.41,d=17.45);
  }
 }
}
module pcb(){
 difference(){
  block(0,0,-1.6,W,H,1.6);
  for(a=[5,W-5])for(b=[5,96,H-5])hole(a,b,-2,3.3,3);
  for(a=[9,W-14])hole(a,85,-2,3.2,3);
  for(a=[mid-19.5,mid+19.5])for(b=[44,96,169])for(i=[-4,4])hole(a,b+i,-2,2.3,3);
 }
}
module tor(y,z=1.6){
 color("#405877")difference(){hole(mid,y,z,32.3,17.5);hole(mid,y,z-1,22.7,20);}
}
module assembly(){
 color("#146669")pcb();
 tor(44);tor(44,19.1);tor(96);tor(169);
 // Approximate RJ shell envelope. Spring fingers, plug and cable clearance require a physical check.
 color("silver")for(y=[-2.4,H-15.6])block(mid-8.325,y,0,16.65,18,13.9);
 for(i=[0:pairs-1])color("#1b252d")block(mid+(i-(pairs-1)/2)*24-4.4,134,0,8.8,10,6.5);
 selector();
 color("silver")block(W-4.6,35.85,0,14.5,9,6);
 for(dx=[51.8,58.5,65.5])color("#b3d77b")block(mid+dx-1.6,63.2,0,3.2,1.6,1.2);
}
assembly();
