//! Continuous intersection-area objective. Build with rustc --edition=2021 -O --crate-type cdylib kernel.rs
use std::ops::{Add,Sub,Mul};
#[derive(Clone,Copy,Debug,Default)] struct P{x:f64,y:f64}
impl Add for P{type Output=P;fn add(self,b:P)->P{P{x:self.x+b.x,y:self.y+b.y}}}
impl Sub for P{type Output=P;fn sub(self,b:P)->P{P{x:self.x-b.x,y:self.y-b.y}}}
impl Mul<f64> for P{type Output=P;fn mul(self,t:f64)->P{P{x:self.x*t,y:self.y*t}}}
fn cross(a:P,b:P)->f64{a.x*b.y-a.y*b.x}
fn dot(a:P,b:P)->f64{a.x*b.x+a.y*b.y}
struct Poly{v:Vec<P>,c:P,r:f64,bb:[f64;4]}
// 0 outside, 1 inside, 2 on boundary (with that edge's direction).
fn locate(p:P,v:&[P],eps:f64)->(u8,P){
 let mut inside=false;
 for k in 0..v.len(){let a=v[k];let b=v[(k+1)%v.len()];let d=b-a;let q=p-a;
  if cross(d,q).powi(2)<=eps*eps*dot(d,d) && dot(q,d)>=-eps && dot(p-b,d)<=eps{return (2,d)}
  if (a.y>p.y)!=(b.y>p.y) && p.x<(b.x-a.x)*(p.y-a.y)/(b.y-a.y)+a.x{inside=!inside}
 } (if inside{1}else{0},P::default())
}
// Integrate the parts of A's oriented boundary lying inside B.
fn boundary(a:&Poly,b:&Poly,eps:f64)->(f64,[f64;3]){
 let mut area=0.;let mut g=[0.;3];let mut ts=Vec::with_capacity(b.v.len()+2);
 for k in 0..a.v.len(){let p=a.v[k];let d=a.v[(k+1)%a.v.len()]-p;let dd=dot(d,d);if dd==0.{continue}
  let r=p+d;
  let (x,y,bx,by)=(p.x.min(r.x)-eps,p.y.min(r.y)-eps,p.x.max(r.x)+eps,p.y.max(r.y)+eps);
  if bx<b.bb[0]||by<b.bb[1]||x>b.bb[2]||y>b.bb[3]{continue}
  ts.clear();ts.push(0.);ts.push(1.);
  for j in 0..b.v.len(){let q=b.v[j];let e=b.v[(j+1)%b.v.len()]-q;let end=q+e;if q.x.max(end.x)<x||q.x.min(end.x)>bx||q.y.max(end.y)<y||q.y.min(end.y)>by{continue}let den=cross(d,e);
   if den*den>1e-28*dd*dot(e,e){let t=cross(q-p,e)/den;let u=cross(q-p,d)/den;if t>0.&&t<1.&&u>=-1e-12&&u<=1.+1e-12{ts.push(t)}}
   else if cross(q-p,d).abs()<=eps*dd.sqrt(){for z in [q,q+e]{let t=dot(z-p,d)/dd;if t>0.&&t<1.{ts.push(t)}}}
  }
  ts.sort_unstable_by(|x,y|x.total_cmp(y));
  for s in ts.windows(2){let dt=s[1]-s[0];if dt<=1e-14{continue}let mid=p+d*((s[0]+s[1])*0.5);let (loc,dir)=locate(mid,&b.v,eps);
   let w=if loc==1{1.}else if loc==2&&dot(d,dir)>0.{0.5}else{0.};if w==0.{continue}
   let seg=d*(dt*w); area+=cross(p+d*s[0],seg)*0.5;
   g[0]+=seg.y;g[1]-=seg.x;
   let rel=mid-a.c;g[2]+=(-seg.y*rel.y-seg.x*rel.x)/a.r;
  }
 }(area,g)
}
/// Caller provides valid, non-aliasing buffers; offsets are nonnegative monotone,
/// polygons simple CCW, radii positive, and all numbers finite.
#[no_mangle]
pub unsafe extern "C" fn evaluate(n:usize,offsets:*const i32,vertices:*const f64,radii:*const f64,state:*const f64,length:f64,width:f64,wall:f64,grad:*mut f64)->f64{
 if n==0{return 0.}let off=std::slice::from_raw_parts(offsets,n+1);let vv=std::slice::from_raw_parts(vertices,2*off[n] as usize);let rr=std::slice::from_raw_parts(radii,n);let ss=std::slice::from_raw_parts(state,3*n);let gg=std::slice::from_raw_parts_mut(grad,3*n);gg.fill(0.);
 let mut polys=Vec::with_capacity(n);let mut result=0.;
 for i in 0..n{let c=P{x:ss[3*i],y:ss[3*i+1]};let (sn,cs)=(ss[3*i+2]/rr[i]).sin_cos();let mut v=Vec::new();let mut bb=[f64::INFINITY,f64::INFINITY,f64::NEG_INFINITY,f64::NEG_INFINITY];
  for j in off[i] as usize..off[i+1] as usize{let x=vv[2*j];let y=vv[2*j+1];let p=P{x:c.x+cs*x-sn*y,y:c.y+sn*x+cs*y};bb[0]=bb[0].min(p.x);bb[1]=bb[1].min(p.y);bb[2]=bb[2].max(p.x);bb[3]=bb[3].max(p.y);v.push(p)}
  // Average ties at extrema to choose a stable subgradient of the AABB penalty.
  for side in 0..4{let axis=side%2;let bound=if side<2{0.}else if axis==0{length}else{width};let violation=if side<2{(bound-bb[side]).max(0.)}else{(bb[side]-bound).max(0.)};if violation==0.{continue}result+=wall*violation*violation;let factor=2.*wall*violation*if side<2{-1.}else{1.};gg[3*i+axis]+=factor;
   let mut rot=0.;let mut count=0.;for p in &v{let val=if axis==0{p.x}else{p.y};if (val-bb[side]).abs()<=1e-12{rot+=if axis==0{-(p.y-c.y)/rr[i]}else{(p.x-c.x)/rr[i]};count+=1.;}}if count>0.{gg[3*i+2]+=factor*rot/count;}
  }polys.push(Poly{v,c,r:rr[i],bb});
 }
 for i in 0..n{for j in i+1..n{let a=&polys[i];let b=&polys[j];if a.bb[0]>=b.bb[2]||b.bb[0]>=a.bb[2]||a.bb[1]>=b.bb[3]||b.bb[1]>=a.bb[3]{continue}
  let scale=(a.bb[2]-a.bb[0]).max(a.bb[3]-a.bb[1]).max(b.bb[2]-b.bb[0]).max(b.bb[3]-b.bb[1]).max(1.);let eps=1e-11*scale;
  let (aa,ga)=boundary(a,b,eps);let (ab,gb)=boundary(b,a,eps);result+=(aa+ab).max(0.);for k in 0..3{gg[3*i+k]+=ga[k];gg[3*j+k]+=gb[k];}
 }}result
}

#[cfg(test)]mod tests{
 use super::*;
 fn run(v:&[f64],off:&[i32],s:&[f64],wall:f64)->(f64,Vec<f64>){let n=s.len()/3;let mut g=vec![0.;s.len()];let r=vec![1.;n];let f=unsafe{evaluate(n,off.as_ptr(),v.as_ptr(),r.as_ptr(),s.as_ptr(),10.,10.,wall,g.as_mut_ptr())};(f,g)}
 const V:[f64;16]=[-1.,-1.,1.,-1.,1.,1.,-1.,1.,-1.,-1.,1.,-1.,1.,1.,-1.,1.];
 #[test]fn rectangles(){let (f,g)=run(&V,&[0,4,8],&[3.,3.,0.,4.,3.,0.],0.);assert!((f-2.).abs()<1e-10);assert!((g[0]-2.).abs()<1e-10);assert!((g[3]+2.).abs()<1e-10);}
 #[test]fn identical_and_touching(){assert!((run(&V,&[0,4,8],&[3.,3.,0.,3.,3.,0.],0.).0-4.).abs()<1e-10);assert_eq!(run(&V,&[0,4,8],&[3.,3.,0.,5.,3.,0.],0.).0,0.);}
 #[test]fn gradients(){let mut s=[0.4,0.7,0.21,1.4,1.2,-0.31];let (_,g)=run(&V,&[0,4,8],&s,2.);for k in 0..6{let old=s[k];let h=1e-6;s[k]=old+h;let hi=run(&V,&[0,4,8],&s,2.).0;s[k]=old-h;let lo=run(&V,&[0,4,8],&s,2.).0;s[k]=old;assert!(((hi-lo)/(2.*h)-g[k]).abs()<1e-5,"{k}: fd={} analytic={}",(hi-lo)/(2.*h),g[k]);}}
 #[test]fn concave_containment(){let v=[0.,0.,3.,0.,3.,1.,1.,1.,1.,3.,0.,3.,0.,0.,0.5,0.,0.5,0.5,0.,0.5];let (f,g)=run(&v,&[0,6,10],&[2.,2.,0.,2.2,2.2,0.],0.);assert!((f-0.25).abs()<1e-10);assert!(g.iter().all(|x|x.abs()<1e-10));}
}
