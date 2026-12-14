// Split ISN R5. Dimensions in mm, X right, KiCad Y down. Model uses Y negated.
// Type -D 'pairs=4' -D 'part="assembly"' or "wall" / "cover".
// Fit study only. The flanged cover is transparent insulating stock.
// Plate must be conductive, screwed to the exposed H1 lands using M3 spacers.
// No contact between the plate underside and signal traces.
pairs=4;
part="assembly";
$fn=52;
mid=pairs==2?36:54;
W=mid+72;
H=213;
seats=concat([for(i=[0:pairs])mid+(i-pairs/2)*24],[W-7]);
posts=[[mid+28,25],[W-6,25],[mid+28,55],[W-4,55]];
module block(x,y,z,w,d,h){translate([x,-y-d,z])cube([w,d,h]);}
module hole(x,y,z,d,h){translate([x,-y,z])cylinder(h=h,d=d);}
module cover(){
 // bottom face z=0 here. Nominal stand-offs 12 mm. Raised closed toggle guard.
 difference(){
  union(){
   block(mid+25,22,0,46,36,2.5);
   block(mid+41,25.5,2.49,22.2,25.0,29.51);
  }
  block(mid+42.8,27.3,-1,18.6,21.4,31);
  for(p=posts)hole(p[0],p[1],-1,2.9,8);
 }
}
module wall(){
 difference(){
  union(){
   block(1,119.5,0,W-2,8,5);
   block(1,125.5,4.99,W-2,1.5,40.5);
  }
  for(a=seats){
   hole(a,123.5,-1,2.5,7);
   // Tap M3. Tighten from PCB bottom through conductive 1.5 mm spacers.

  }
 }
}
module pcb(){
 difference(){
  block(0,0,-1.6,W,H,1.6);
  for(p=posts)hole(p[0],p[1],-2,2.8,3);
  for(a=seats)hole(a,123.5,-2,3.3,3);
  for(a=[5,W-5])for(b=[5,96,H-5])hole(a,b,-2,3.3,3);
  for(a=[9,W-14])hole(a,85,-2,3.2,3);
  for(a=[mid-19.5,mid+19.5])for(b=[44,96,169])for(i=[-4,4])hole(a,b+i,-2,2.3,3);
 }
}
module tor(y,z=1.6){
 color("#405877")difference(){hole(mid,y,z,32.3,17.5);hole(mid,y,z-1,22.7,20);}
}
module seats_hw(){
 for(x=seats)color("#e5bd72")difference(){hole(x,123.5,0,6.2,1.5);hole(x,123.5,-1,3.3,4);}
 for(p=posts)color("#e6e4dc")difference(){hole(p[0],p[1],0,5.2,12);hole(p[0],p[1],-1,2.55,14);}
}
module assembly(){
 color("#146669")pcb();
 tor(44);tor(44,19.1);tor(96);tor(169);
 // Approximate RJ shell envelope. Spring fingers, plug and cable clearance require a physical check.
 color("silver")for(y=[-2.4,H-15.6])block(mid-8.325,y,0,16.65,18,13.9);
 for(i=[0:pairs-1])color("#1b252d")block(mid+(i-(pairs-1)/2)*24-4.4,134,0,8.8,10,6.5);
 color("#477083")block(mid+44.62,31.395,0,16.76,13.21,10);
 color("silver"){hole(mid+53,38,10,6.4,9);hole(mid+53,38,19,3,11);}
 color("#d6a647")block(W-4.6,35.85,-.5,14.5,9,6);
 seats_hw();
 color("#c2c8cb")translate([0,0,1.5])wall();
 color([.66,.88,.90,.45])translate([0,0,12])cover();
}
if(part=="assembly")assembly();
if(part=="wall")translate([-1,127.5,0])wall();
if(part=="cover")translate([-mid-25,58,0])cover();

