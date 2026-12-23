import {T,PI,TAU,sin,cos,abs,min,max,hypot,exp,sqrt,lerp,cl,ease,ss,q,qa,RM,LITE,gl,rig,boot} from 'lib';
// One garden rose, 66 petals, and the bunch it ends up in. The petals are real shapes that move; their skin and light were rendered in Blender Cycles (src/rose5.py, bunch5.py, shot5.py, frames5.py, pack5.py).
// Every picture is thrown back from its own camera onto the shape it was made from. Where a picture does not see a petal, the light baked for both of its sides fills in, so nothing smears between two pictures.
const VER='?v=11',NP=66,V=(...a)=>new T.Vector3(...a),GROUND=[0xDD/255,0xDF/255,0xEA/255],TAPS=LITE?5:8;

/* ── reading the packed files: numbers as low bytes then high bytes, gzip; grids as differences */
async function open(u){const r=await fetch(u+VER);if(!r.ok)throw Error(u);const b=new Uint8Array(await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()),n=new Uint32Array(b.buffer,0,1)[0],head=JSON.parse(new TextDecoder().decode(b.subarray(4,4+n))),lo=4+n,hi=lo+(b.length-lo)/2;let o=0;
  const next=()=>{const z=b[lo+o]|b[hi+o++]<<8;return z&1?-(z+1>>1):z>>1},
  grid=(n,m)=>{const A=new Int32Array(n*m);for(let i=0;i<n;i++)for(let j=0;j<m;j++)A[i*m+j]=next()+(j?A[i*m+j-1]:0);for(let j=0;j<m;j++)A[m+j]+=n>1?A[j]:0;for(let i=2;i<n;i++)for(let j=0;j<m;j++)A[i*m+j]+=2*A[(i-1)*m+j]-A[(i-2)*m+j];return A},
  // colours for the front and the back of every point, in steps of 3, told as the change against the set before, the back against the front
  light=(n,last)=>{const A=new Uint8Array(n*6);for(let c=0;c<6;c++){let v=0;for(let i=c;i<n*6;i+=6)A[i]=(v+=next())*3+(last?last[i]:0)+(c>2?A[i-3]-(last?last[i-3]:0):0)}return A};return{head,next,grid,light}}
const f3=a=>new T.BufferAttribute(a,3),f1=a=>new T.BufferAttribute(a,1),ix=a=>new T.BufferAttribute(new Uint32Array(a),1);
const sides=(A,n)=>[0,3].map(s=>{const C=new Uint8Array(n*4);for(let i=0;i<n;i++)for(let k=0;k<3;k++)C[i*4+k]=A[i*6+s+k];return new T.BufferAttribute(C,4,true)});
// index of a grid of rows x columns; wrap 2: the last column joins the first
const mesh=(I,b,n,m,w)=>{const c=w==2?m:m-1;for(let i=0;i<n-1;i++)for(let j=0;j<c;j++){const a=b+i*m+j,d=b+i*m+(j+1)%m;I.push(a,a+m,d+m,a,d+m,d)}};

/* ── pictures: avif, or webp where the browser cannot read that; larger ones (-l) for a big screen with two dots to a pixel. They are decoded off the main thread; colours under the clear parts are needed, so no premultiplying */
const AVIF=fetch('data:image/avif;base64,AAAAIGZ0eXBhdmlmAAAAAGF2aWZtaWYxbWlhZk1BMUIAAADrbWV0YQAAAAAAAAAhaGRscgAAAAAAAAAAcGljdAAAAAAAAAAAAAAAAAAAAAAOcGl0bQAAAAAAAQAAAB5pbG9jAAAAAEQAAAEAAQAAAAEAAAETAAAAIgAAAChpaW5mAAAAAAABAAAAGmluZmUCAAAAAAEAAGF2MDFDb2xvcgAAAABqaXBycAAAAEtpcGNvAAAAFGlzcGUAAAAAAAAAAgAAAAIAAAAQcGl4aQAAAAADCAgIAAAADGF2MUOBAAwAAAAAE2NvbHJuY2x4AAEADQAGgAAAABdpcG1hAAAAAAAAAAEAAQQBAoMEAAAAKm1kYXQSAAoIGAA2iAhoNCAyFBxHh4Xd0000wsAAAJA1jhblKIxx').then(r=>r.blob()).then(createImageBitmap).then(()=>1,()=>0),DENSE=!LITE&&innerHeight*min(devicePixelRatio||1,2)>1350;
const LD=new T.ImageBitmapLoader().setOptions({premultiplyAlpha:'none',colorSpaceConversion:'none'}),img=async(n,big='')=>{const a=await AVIF;return new Promise((k,x)=>LD.load(`m/${n}${a?big+'.avif':'.webp'}`+VER,i=>{const t=new T.Texture(i);t.flipY=false;t.generateMipmaps=false;t.minFilter=t.magFilter=T.LinearFilter;t.needsUpdate=true;k(t)},undefined,x))},pic=n=>img(n,DENSE?'-l':'');
const dot=new T.DataTexture(new Uint8Array([180,90,85,255]),1,1);dot.needsUpdate=true;
const eye=(t,a,e,d)=>V(sin(a)*cos(e),sin(e),cos(a)*cos(e)).multiplyScalar(d).add(V(...t));
class Frame{constructor(n,f){this.n=n;this.key=f.o;this.at=eye(f.t,f.a,f.e,f.d);const c=this.cam=new T.Camera;c.matrixAutoUpdate=c.matrixWorldAutoUpdate=false;c.matrixWorld.lookAt(this.at,V(...f.t),V(0,1,0)).setPosition(this.at);c.matrixWorldInverse.copy(c.matrixWorld).invert();const[l,r,b,t]=f.box,z=4;c.projectionMatrix.makePerspective(l*z,r*z,t*z,b*z,z,400);c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    this.m=new T.Matrix4().multiplyMatrices(c.projectionMatrix,c.matrixWorldInverse);this.w=new T.Vector4(...f.w);this.pic=this.ids=null;this.lit=null;this.r=0}}

/* ── the skin: pictures over baked light */
const TURN='vec3 spin(vec4 q,vec3 p){return p+2.*cross(q.xyz,cross(q.xyz,p)+q.w*p);}';
const BEND='uniform vec3 H,D;uniform float gid;vec3 bend(vec3 p,float me,float up){if(dot(D,D)<1e-7)return p;float d2=dot(p-H,p-H),f=exp(-d2*.5);if(abs(me-gid)<.5)f=max(f,.30+.70*exp(-d2*.10));return p+D*f*up;}';
// a petal goes from one key to the next as a whole piece that turns, while its shape changes a little: nothing shrinks on the way.
// As long as the petals lie wrapped round each other they go round the axis instead, so that the layers keep their order
const PETAL=`attribute vec3 bP,q0,q1,q2;attribute vec2 disc;attribute float id;uniform sampler2D fly;uniform float pair,k,far,tight,first,tile0;uniform mat4 P0,P1,P2,rest;varying vec4 a,b,c;varying vec2 dc;varying float me,tl,own;invariant gl_Position;${TURN}${BEND}
void main(){me=id+first;tl=id*2.+tile0;dc=disc;own=k;vec3 p=position;if(tight>.5){float s=atan(p.z,p.x),d=atan(bP.z,bP.x)-s;d-=6.28319*floor(d/6.28319+.5);s+=d*k;p=vec3(mix(length(p.xz),length(bP.xz),k)*vec2(cos(s),sin(s)),mix(p.y,bP.y,k)).xzy;}else if(k>0.){ivec2 t=ivec2(int(id+.5),int(pair+.5)*3);vec4 r=texelFetch(fly,t,0),A=texelFetch(fly,t+ivec2(0,1),0),B=texelFetch(fly,t+ivec2(0,2),0);float w=k;if(far>.5){w=clamp(k*1.7-(1.-id/65.)*.7,0.,1.);w=w*w*(3.-2.*w);own=w;}
  float h=acos(clamp(r.w,-1.,1.));vec3 x=h>1e-3?r.xyz/sin(h):vec3(0.,1.,0.);p=mix(position-A.xyz,spin(vec4(-r.xyz,r.w),bP-B.xyz),w);p=spin(vec4(x*sin(h*w),cos(h*w)),p)+mix(A.xyz,B.xyz,w);if(far>.5)p.y+=sin(w*3.14159)*3.;}
 a=P0*(rest*vec4(q0,1.));b=P1*(rest*vec4(q1,1.));c=P2*(rest*vec4(q2,1.));vec4 w4=modelMatrix*vec4(p,1.);w4.xyz=bend(w4.xyz,id,smoothstep(-1.,.4,disc.y));gl_Position=projectionMatrix*viewMatrix*w4;}`;
const PART=`attribute vec3 bP,q0,q1,q2;attribute vec4 f0,f1,f2,b0,b1,b2;attribute float id;uniform float k,first;uniform mat4 P0,P1,P2,rest;varying vec4 a,b,c;varying vec3 F0,F1,F2,B0,B1,B2;varying float me;${BEND}
#ifdef PAPER
attribute vec2 sh;varying vec2 pp;
#endif
void main(){
#ifdef PAPER
pp=sh;
#endif
me=id+first;F0=f0.rgb;F1=f1.rgb;F2=f2.rgb;B0=b0.rgb;B1=b1.rgb;B2=b2.rgb;a=P0*(rest*vec4(q0,1.));b=P1*(rest*vec4(q1,1.));c=P2*(rest*vec4(q2,1.));vec4 w4=modelMatrix*vec4(mix(position,bP,k),1.);w4.xyz=bend(w4.xyz,-9.,.4);gl_Position=projectionMatrix*viewMatrix*w4;}`;
// about 1 % of fine grain, as in a photograph
const GRAIN='float grain(){vec3 q=fract(gl_FragCoord.xyx*.1031);q+=dot(q,q.yzx+33.33);return 1.+(fract((q.x+q.y)*q.z)-.5)*.034;}';
const LOOK=GRAIN+`uniform sampler2D T0,T1,T2,I0,I1,I2;uniform vec3 W,Q,X;varying vec4 a,b,c;varying float me;const vec3 e=vec3(.03);
float hit(sampler2D t,vec2 u,float n){vec2 s=floor(textureLod(t,u,0.).rg*255.+.5);return step(abs(s.x+s.y*256.-n),.5);}
float inn(vec2 u){vec2 d=abs(u-.5);return step(max(d.x,d.y),.4995);}
// does this picture see this side of this petal here, and not just the rim of a neighbour
#ifdef PAPER
#define RIM 5.
#define LIM .86,1.12
#define AGREE .16,.34
#else
#define RIM 5.
#define LIM .4,1.9
#define AGREE .55,1.
#endif
float see(sampler2D t,vec2 u,float n){vec2 r=RIM/vec2(textureSize(t,0));float s=0.;for(int i=0;i<${TAPS};i++){float g=float(i)*${(TAU/TAPS).toFixed(4)};s+=hit(t,u+vec2(cos(g),sin(g))*r,n);}return smoothstep(.62,1.,s/${TAPS}.)*hit(t,u,n)*inn(u);}
vec3 Wo;struct Sum{vec3 d;float w,a,aw;vec3 ex;float x;};
void add(inout Sum S,sampler2D t,sampler2D i,vec2 u,float w,float x,float n,vec3 l,float sq){if(w<=0.)return;float s=x>=1.?inn(u):mix(see(i,u,n),inn(u),x);vec4 c=textureLod(t,vec2(u.x,1.-u.y),0.);s*=mix(1.-smoothstep(AGREE,abs(log2((c.g+e.g)/(l.g+e.g)))),1.,x);float o=inn(u)*w;S.a+=c.a*o;S.aw+=o;if(s<=0.)return;w*=s*sq;S.d+=clamp((c.rgb+e)/(l+e),LIM)*w;S.w+=w;S.ex+=c.rgb*x*s;S.x+=x*s;}
vec4 skin(float n,vec3 l0,vec3 l1,vec3 l2,vec3 l){vec2 u0=a.xy/a.w*.5+.5,u1=b.xy/b.w*.5+.5,u2=c.xy/c.w*.5+.5;
 vec3 sq=vec3(abs(dFdx(u0.x)*dFdy(u0.y)-dFdx(u0.y)*dFdy(u0.x)),abs(dFdx(u1.x)*dFdy(u1.y)-dFdx(u1.y)*dFdy(u1.x)),abs(dFdx(u2.x)*dFdy(u2.y)-dFdx(u2.y)*dFdy(u2.x)));sq=min(vec3(1.),.25+1.5*sq/(dot(sq,step(vec3(.001),Wo*Q))+1e-12)); // a picture that looks at this spot from the side counts less
 Sum S=Sum(vec3(0.),0.,0.,0.,vec3(0.),0.);add(S,T0,I0,u0,Wo.x*Q.x,X.x,n,l0,sq.x);add(S,T1,I1,u1,Wo.y*Q.y,X.y,n,l1,sq.y);add(S,T2,I2,u2,Wo.z*Q.z,X.z,n,l2,sq.z);
 float w0=.10*(1.-S.x);vec3 o=(l+e)*(S.d+w0)/(S.w+w0)-e;o=mix(o,S.ex/max(S.x,1e-4),min(S.x,1.));return vec4(o,S.aw>.02?S.a/S.aw:1.);}
`;
const FPETAL=LOOK+`uniform sampler2D L0,L1,L2;uniform vec2 tiles;uniform float far;varying vec2 dc;varying float tl,own;
vec3 lamp(sampler2D t,float n){vec2 s=vec2(textureSize(t,0)),at=vec2(mod(n+.5,tiles.x)-.5,floor((n+.5)/tiles.x));return texture2D(t,(at+.5+dc*(.5-1.5/tiles.y))*tiles.y/s).rgb;}
void main(){float f=gl_FrontFacing?0.:1.,n=floor(tl+.5)+f;vec3 l0=lamp(L0,n),l1=W.y>0.?lamp(L1,n):l0,l2=W.z>0.?lamp(L2,n):l0;Wo=far>.5&&W.y>0.?vec3((1.-own)*(1.-W.z),own*(1.-W.z),W.z):W;gl_FragColor=vec4(skin(floor(me+.5)*2.+2.-f,l0,l1,l2,l0*Wo.x+l1*Wo.y+l2*Wo.z).rgb*grain(),1.);}`;
const FPART=LOOK+`uniform float teeth;varying vec3 F0,F1,F2,B0,B1,B2;
#ifdef PAPER
varying vec2 pp;uniform float crisp;vec2 h2(vec2 p){return fract(sin(vec2(dot(p,vec2(127.1,311.7)),dot(p,vec2(269.5,183.3))))*43758.5453);}
// small flat faces with sharp folds between them, as in paper that has been handled
float crum(vec2 p){vec2 i=floor(p),f=p-i;float a=9.,b=9.,t=0.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y),r=g+h2(i+g)-f;float d=dot(r,r);if(d<a){b=a;a=d;t=dot(r,h2(i+g+37.)-.5);}else b=min(b,d);}return t*1.5-.22*(1.-smoothstep(0.,.07,sqrt(b)-sqrt(a)));}
#endif
void main(){bool f=gl_FrontFacing;vec3 l0=f?F0:B0,l1=f?F1:B1,l2=f?F2:B2;Wo=W;
#ifdef PAPER
Wo=vec3(0.,0.,1.);
#endif
vec4 o=skin(floor(me+.5)*2.+(f?2.:1.),l0,l1,l2,l0*W.x+l1*W.y+l2*W.z);if(teeth>.5&&o.a<.5)discard;
#ifdef PAPER
o.rgb*=1.+crisp*(.13*crum(pp*.17)+.07*crum(pp*.47+9.));
#endif
gl_FragColor=vec4(o.rgb*grain(),1.);}`;
const FID='varying float me;void main(){float n=floor(me+.5)*2.+(gl_FrontFacing?2.:1.);gl_FragColor=vec4(mod(n,256.)/255.,floor(n/256.)/255.,0.,1.);}';
const mat4=()=>({value:new T.Matrix4}),tx=()=>({value:dot});
const looks=()=>({T0:tx(),T1:tx(),T2:tx(),I0:tx(),I1:tx(),I2:tx(),L0:tx(),L1:tx(),L2:tx(),P0:mat4(),P1:mat4(),P2:mat4(),W:{value:V(1,0,0)},Q:{value:V(0,0,0)},X:{value:V(0,0,0)}});
const HAND={H:{value:V(0,-999,0)},D:{value:V(0,0,0)},gid:{value:-1}},NOHAND={H:{value:V(0,-999,0)},D:{value:V(0,0,0)},gid:{value:-1}};
function skin(vs,fs,U){const o={side:T.DoubleSide,forceSinglePass:true,uniforms:U,vertexShader:vs},m=new T.ShaderMaterial({...o,fragmentShader:fs});m.userData.id=new T.ShaderMaterial({...o,fragmentShader:FID});return m}
function part(par,A,index,m,order=1){const g=new T.BufferGeometry;for(const k in A)g.setAttribute(k,A[k]);g.setIndex(index);const o=new T.Mesh(g,m);o.frustumCulled=false;o.renderOrder=order;par.add(o);return o}
// depth first, so that the costly skin is worked out once per pixel however many petals lie behind each other
function under(o){const m=new T.ShaderMaterial({side:T.DoubleSide,forceSinglePass:true,colorWrite:false,uniforms:o.material.uniforms,vertexShader:o.material.vertexShader,fragmentShader:'void main(){gl_FragColor=vec4(1.);}'}),d=new T.Mesh(o.geometry,m);d.frustumCulled=false;d.renderOrder=0;d.userData.under=1;o.parent.add(d);return d}
// up to three pictures at a time, with their shares; sl = [[frame, share, exact], ...]
function wear(U,sl){for(let i=0;i<3;i++){const s=sl[i],f=s?.[0],c='xyz'[i];U.W.value[c]=s?s[1]:0;U.Q.value[c]=f?.pic&&f.ids?f.r:0;U.X.value[c]=f?.pic&&f.ids?s[2]*(f.r>=1?1:0):0;if(!f)continue;U['T'+i].value=f.pic||dot;U['I'+i].value=f.ids||dot;U['L'+i].value=f.lit||f.near?.lit||dot;U['P'+i].value.copy(f.m)}}

// The file holds 24 to 64 rays for every petal. One more on the curve between every two of them takes the corners off the rims; Akima's slopes, so that a sharp nick stays sharp. Worked out when a key is first needed
function curve(P,from,to,nv,turn){const F=new Float32Array(nv*3),D=new Float32Array(192),S=new Float32Array(192),w=new Float32Array(64);from.forEach(({na,R,ray,b},p)=>{F.set(P.subarray(b*3,b*3+3),to[p].b*3);const gap=j=>(ray[j+1]??ray[0]+turn)-ray[j];
  for(let i=0;i<R.length;i++){const a=(b+1+i*na)*3,z=(to[p].b+1+i*na*2)*3,m=na*3;for(let j=0;j<na;j++)for(let c=j*3,h=gap(j);c<j*3+3;c++)D[c]=(P[a+(c+3)%m]-P[a+c])/h;
    for(let j=0,o=m-3;j<na;o=j++*3)w[j]=hypot(D[j*3]-D[o],D[j*3+1]-D[o+1],D[j*3+2]-D[o+2])+1e-5;
    for(let j=0;j<na;j++){const u=w[(j+1)%na],v=w[(j+na-1)%na];for(let c=j*3;c<j*3+3;c++)S[c]=(u*D[(c+m-3)%m]+v*D[c])/(u+v)}
    for(let j=0;j<na;j++)for(let c=j*3,h=gap(j)/8,o=z+j*6;c<j*3+3;c++,o++){F[o]=P[a+c];F[o+3]=(P[a+c]+P[a+(c+3)%m])/2+h*(S[c]-S[(c+3)%m])}}});return F}
/* ── the rose you can touch */
function rose(f,par,FR){const{head,next,grid}=f,{q,keys:KEY,ri,nr,turn}=head,PK=head.grid.map(([na,k,ray])=>({na,R:ri[k],ray})),G=PK.map(({na,R,ray})=>({na:na*2,R,ray:ray.flatMap((a,j)=>[a,(a+(ray[j+1]??ray[0]+head.na))/2])})),nv=G.reduce((s,g)=>s+1+g.na*g.R.length,0),KP=[],id=new Float32Array(nv),disc=new Float32Array(nv*2),I=[],J=[],K=KEY.length,far=n=>1-(1-n/nr)**1.55;let b=0;
  G.forEach(({na,R,ray},p)=>{G[p].b=b;id.fill(p,b,b+1+na*R.length);R.forEach((r,i)=>{for(let j=0;j<na;j++){const o=b+1+i*na+j,a=ray[j]/head.na*TAU;disc[o*2]=far(r)*sin(a);disc[o*2+1]=far(r)*cos(a)}});
    // full index, and one with the rays of the file for the roses further back, on a phone with every other of them
    const all=R.map((_,i)=>i);for(const[L,st,rs]of[[I,1,all],LITE?[J,4,R.length>7?[1,3,5,8]:[1,3,6]]:[J,2,all]])for(let j=0;j<na;j+=st){const n=(j+st)%na,at=(i,j)=>b+1+i*na+j;L.push(b,at(rs[0],j),at(rs[0],n));for(let i=1;i<rs.length;i++)L.push(at(rs[i-1],j),at(rs[i],j),at(rs[i],n),at(rs[i-1],j),at(rs[i],n),at(rs[i-1],n))}b+=1+na*R.length});let n0=0;for(const g of PK){g.b=n0;n0+=1+g.na*g.R.length}
  const fly=new Float32Array(NP*3*(K-1)*4),mid=(P,{na,R,b})=>{const m=1+na*R.length,c=[0,0,0];for(let i=b*3,e=(b+m)*3;i<e;i+=3)for(let k=0;k<3;k++)c[k]+=P[i+k]/m;return c},M3=new T.Matrix4,Q4=new T.Quaternion;
  for(let k=0;k<K;k++){const P=new Float32Array(n0*3),L=KP[k-1];PK.forEach(({na,R,b},p)=>{const t=turn[k][p],m=na*R.length,c=[next(),next(),next()],g=[0,1,2].map(()=>grid(R.length,na));
      for(let v=0;v<=m;v++){const o=(b+v)*3;for(let i=0;i<3;i++)P[o+i]=t[9+i]+(v?g[i][v-1]:c[i])*q+(L?t[i*3]*L[o]+t[i*3+1]*L[o+1]+t[i*3+2]*L[o+2]:0)}
      if(k){M3.set(t[0],t[1],t[2],0,t[3],t[4],t[5],0,t[6],t[7],t[8],0,0,0,0,1);Q4.setFromRotationMatrix(M3);if(Q4.w<0)Q4.set(-Q4.x,-Q4.y,-Q4.z,-Q4.w);const row=r=>((k-1)*3+r)*NP*4+p*4;fly.set([Q4.x,Q4.y,Q4.z,Q4.w],row(0));fly.set(mid(L,PK[p]),row(1));fly.set(mid(P,PK[p]),row(2))}});KP[k]=P}
  const ft=new T.DataTexture(fly,NP,3*(K-1),T.RGBAFormat,T.FloatType);ft.needsUpdate=true;
  // stem, sepals, leaves: only the sepals move
  const gn=head.green.reduce((s,[,n,m])=>s+n*m,0),GP=[],gid=new Float32Array(gn),gb=[],gix=(...a)=>{const I=[];for(const i of a){const[,n,m,w]=head.green[i];mesh(I,gb[i],n,m,w)}return I};b=0;head.green.forEach(([,n,m],i)=>{gid.fill(NP+i,b,b+n*m);gb.push(b);b+=n*m});let last;
  for(let k=0;k<K-1;k++){const A=last?last.slice():new Int32Array(gn*3);head.green.forEach(([,n,m],i)=>{if(last&&i>4)return;for(let c=0;c<3;c++){const g=grid(n,m);for(let v=0;v<g.length;v++)A[(gb[i]+v)*3+c]=g[v]+(last?A[(gb[i]+v)*3+c]:0)}});last=A;GP.push(Float32Array.from(A,v=>v*q))}
  const GL={};let l;for(const n of head.lit)GL[n]=sides(l=f.light(gn,l),gn);
  const KB=[],kb=k=>KB[k]??=f3(KP[k]=curve(KP[k],PK,G,nv,head.na)),GB=GP.map(f3),at=o=>KEY.indexOf(o),still={id:f1(id),disc:new T.BufferAttribute(disc,2)},root=new T.Group,green=new T.Group,U={...looks(),...HAND,fly:{value:ft},pair:{value:0},k:{value:0},far:{value:0},tight:{value:0},first:{value:0},tile0:{value:0},tiles:{value:new T.Vector2(12,48)},rest:mat4()},GU={...U,k:{value:0},teeth:{value:0},Q:{value:V(0,0,0)}},LU={...GU,teeth:{value:1}};par.add(root);root.add(green);
  const z=kb(at(.36)),gz=GB[at(.8)],full=ix(I),pt=part(root,{position:z,bP:z,q0:z,q1:z,q2:z,...still},full,skin(PETAL,FPETAL,U)),[c0,c1]=GL.a80,g0={position:gz,bP:gz,q0:gz,q1:gz,q2:gz,id:f1(gid),f0:c0,b0:c1,f1:c0,b1:c1,f2:c0,b2:c1},gm=skin(PART,FPART,GU),stem=part(green,{...g0},ix(gix(0,1,2,3,4,5,6)),gm),lm=skin(PART,FPART,LU),leaf=[[7,8,9,10,11,12,13,14],...[0,1,2].map(s=>[0,1,2,3,4].map(i=>15+s*5+i).concat(30+s))].map(a=>part(green,{...g0},ix(gix(...a)),lm)),all=[stem,...leaf];under(pt);
  const me={root,green,stem,pt,U,GU,KEY,GB,G,still,gid,gix,few:ix(J),kb,open:0,seg:0,
    // leaves and thorns come off before the stem goes into the bunch
    strip(v){leaf.forEach((o,l)=>{const t=cl(v*2.4-l*.3,0,1.4);o.visible=t<1.4;o.position.set(sin(l*2+1)*6*t,-34*t*t,cos(l*2+1)*5*t)})},
    // o: how open. sl: the pictures it wears
    set(o,sl){me.open=o;let i=0;while(i<K-2&&o>KEY[i+1])i++;me.seg=i;const g=pt.geometry,gi=min(i,K-2),gj=min(i+1,K-2);U.k.value=cl((o-KEY[i])/(KEY[i+1]-KEY[i]));GU.k.value=LU.k.value=gi==gj?0:U.k.value;U.pair.value=i;U.far.value=i==K-2?1:0;U.tight.value=KEY[i+1]<.37?1:0;g.setAttribute('position',kb(i));g.setAttribute('bP',kb(i+1));
      for(const m of all){m.geometry.setAttribute('position',GB[gi]);m.geometry.setAttribute('bP',GB[gj])}
      wear(U,sl);for(let j=0;j<3;j++){const f=sl[j]?.[0];GU.Q.value.setComponent(j,f?.tile<0?0:U.Q.value.getComponent(j));if(!f)continue;const k=at(f.key);          // no leaves in the picture of the laid-out petals
        g.setAttribute('q'+j,kb(k));const[a,b]=GL[f.n]||GL[f.like]||GL.a80;for(const m of all){m.geometry.setAttribute('q'+j,GB[min(k,K-2)]);m.geometry.setAttribute('f'+j,a);m.geometry.setAttribute('b'+j,b)}}},
    // which petal is under the finger
    hit(cam,x,y){const A=KP[me.seg],B=KP[me.seg+1],k=U.k.value;if(nowAt!=me.open){nowAt=me.open;for(let i=0;i<now.length;i++)now[i]=A[i]+(B[i]-A[i])*k;G.forEach(({b,na,R},p)=>{const m=1+na*R.length,c=mid(now,G[p]);let r=0;for(let i=b*3;i<(b+m)*3;i+=3)r=max(r,(now[i]-c[0])**2+(now[i+1]-c[1])**2+(now[i+2]-c[2])**2);cen.set([...c,r],p*4)})}
      ray.setFromCamera(ndc.set(x,y),cam);const o=ray.ray.origin,d=ray.ray.direction;let best=1e9,id=-1;for(let p=0;p<NP;p++){const a=cen[p*4]-o.x,b=cen[p*4+1]-o.y,c=cen[p*4+2]-o.z,t=a*d.x+b*d.y+c*d.z;if(a*a+b*b+c*c-t*t>cen[p*4+3])continue;
        for(let i=from[p];i<from[p+1];i+=3){const u=I[i]*3,v=I[i+1]*3,w=I[i+2]*3,e1x=now[v]-now[u],e1y=now[v+1]-now[u+1],e1z=now[v+2]-now[u+2],e2x=now[w]-now[u],e2y=now[w+1]-now[u+1],e2z=now[w+2]-now[u+2],px=d.y*e2z-d.z*e2y,py=d.z*e2x-d.x*e2z,pz=d.x*e2y-d.y*e2x,det=e1x*px+e1y*py+e1z*pz;if(abs(det)<1e-9)continue;const tx=o.x-now[u],ty=o.y-now[u+1],tz=o.z-now[u+2],a=(tx*px+ty*py+tz*pz)/det;if(a<0||a>1)continue;const qx=ty*e1z-tz*e1y,qy=tz*e1x-tx*e1z,qz=tx*e1y-ty*e1x,b=(d.x*qx+d.y*qy+d.z*qz)/det;if(b<0||a+b>1)continue;const t=(e2x*qx+e2y*qy+e2z*qz)/det;if(t>0&&t<best){best=t;id=p}}}return id<0?null:{id,at:V(0,0,0).copy(o).addScaledVector(d,best)}}},
  now=new Float32Array(nv*3),cen=new Float32Array(NP*4),ray=new T.Raycaster,ndc=new T.Vector2,from=[0];let nowAt=-1;G.forEach(({na,R},p)=>from.push(from[p]+na*3*(1+2*(R.length-1))));return me}

/* ── the ground behind: how much of the window's light the flower keeps from it, also from Cycles */
function ground(sc,cam){const U={S:tx(),F:tx(),n:{value:V(0,0,0)},W:{value:V(0,0,0)},b0:{value:new T.Vector4(0,1,0,1)},b1:{value:new T.Vector4(0,1,0,1)},b2:{value:new T.Vector4(0,1,0,1)},Pi:{value:cam.projectionMatrixInverse}},g=new T.BufferGeometry;g.setAttribute('position',new T.Float32BufferAttribute([-1,-1,0,3,-1,0,-1,3,0],3));
  const m=new T.Mesh(g,new T.ShaderMaterial({depthTest:false,depthWrite:false,blending:T.NoBlending,uniforms:U,vertexShader:'uniform mat4 Pi;varying vec2 s,u;void main(){vec4 v=Pi*vec4(position.xy,-1.,1.);s=-v.xy/v.z;u=position.xy*.5+.5;gl_Position=vec4(position.xy,1.,1.);}',
    fragmentShader:`uniform sampler2D S,F;uniform vec3 n,W;uniform vec4 b0,b1,b2;varying vec2 s,u;
vec3 sh(float n,vec4 b,float w,float t){if(w<=0.)return vec3(0.);vec2 p=vec2((s.x-b.x)/(b.y-b.x),(b.w-s.y)/(b.w-b.z));if(n<-.5){vec2 e=smoothstep(vec2(0.),vec2(.06),min(p,1.-p));return w*mix(vec3(1.),texture2D(F,p).rgb*.4+.6,e.x*e.y);}return w*mix(vec3(1.),texture2D(S,(vec2(mod(n+.5,4.)-.5,floor((n+.5)/4.))+clamp(p,.01,.99))*.25).rgb*.4+.6,t);}
void main(){float t=smoothstep(.03,.33,1.-u.y);vec3 r=sh(n.x,b0,W.x,t)+sh(n.y,b1,W.y,t)+sh(n.z,b2,W.z,t)+1.-dot(W,vec3(1.));r=min(r+(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5)-.5)/255.,1.);const vec3 G=vec3(${GROUND.map(v=>v.toFixed(5))});float a=1.-min(r.x,min(r.y,r.z));gl_FragColor=vec4(G*(r-1.+a),a);}`}));m.frustumCulled=false;m.renderOrder=-9;sc.add(m);
  return{m,U,set(sl,land){for(let i=0;i<3;i++){const s=sl[i],c='xyz'[i],f=s?.[0];U.W.value[c]=s?s[1]*(f.tile<0?land:1):0;if(f){U.n.value[c]=f.tile;U['b'+i].value.copy(f.w)}}}}}

/* ── when nothing moves any more, the Cycles picture itself lies over the shapes it was made from: the same pixels, only the outlines get finer */
function photo(sc){const U={t:tx(),o:{value:0}},g=new T.BufferGeometry,m=new T.Mesh(g,new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,uniforms:U,vertexShader:'attribute vec2 uv2;varying vec2 u;void main(){u=uv2;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}',fragmentShader:GRAIN+'uniform sampler2D t;uniform float o;varying vec2 u;void main(){vec4 c=texture2D(t,u);gl_FragColor=vec4(c.rgb*grain(),c.a*o);}'}));
  g.setAttribute('position',new T.BufferAttribute(new Float32Array(12),3));g.setAttribute('uv2',new T.BufferAttribute(new Float32Array([0,1,1,1,1,0,0,0]),2));g.setIndex([0,1,2,0,2,3]);m.frustumCulled=false;m.renderOrder=9;sc.add(m);let on;const v=V(0,0,0);
  return(F,o)=>{m.visible=!!F&&o>.002;U.o.value=o;if(!F||F==on)return;on=F;U.t.value=F.pic;const[l,r,b,t]=F.box;[[l,b],[r,b],[r,t],[l,t]].forEach(([x,y],i)=>{v.set(x,y,-1).multiplyScalar(F.d).applyMatrix4(F.cam.matrixWorld).toArray(g.attributes.position.array,i*3)});g.attributes.position.needsUpdate=true}}

/* ── the stems that gather round it, the string and the paper (src/bunch5.py) */
const pause=()=>new Promise(r=>setTimeout(r,20));                                 // reading it all in one go would hold up the page
async function bunch(f,A,par,FR,L){const{head,grid}=f,{q,parts,tie:tp,ws,folds}=head,N=parts.reduce((s,p)=>s+p[1]*p[2],0),P=new Float32Array(N*3),id=new Float32Array(N),tie=V(...tp),all=new T.Group,at=[];let b=0;
  parts.forEach(([k,n,m,w,g],i)=>{at.push(b);id.fill(675+i,b,b+n*m);for(let c=0;c<3;c++){const a=grid(n,m);for(let v=0;v<a.length;v++)P[(b+v)*3+c]=a[v]*q}b+=n*m});await pause();const l1=f.light(N);await pause();const l2=f.light(N,l1);await pause();
  const[f0,b0]=sides(l1,N),[f2,b2]=sides(l2,N),p=f3(P),AT={position:p,bP:p,q0:p,q1:p,q2:p,id:f1(id),f0,b0,f1:f0,b1:b0,f2,b2},U={...looks(),...NOHAND,k:{value:0},first:{value:0},rest:mat4(),teeth:{value:1}},M=skin(PART,FPART,U),up=V(0,1,0),items=[];
  await pause();const rg=f.light(head.green),[ga,gb]=sides(rg,head.green),few=A.gix(0,1,2,3,4,5);
  head.groups.forEach((e,i)=>{const o=new T.Group,inn=new T.Group;o.position.copy(tie);inn.position.copy(tie).negate();o.add(inn);all.add(o);const I=[];parts.forEach(([,n,m,w,g],j)=>{if(g==i)mesh(I,at[j],n,m,w)});part(inn,AT,ix(I),M);
    if(e.rose!=null){const h=head.roses[e.rose],r=new T.Group,k=A.KEY.indexOf(h.key),z=A.kb(k),gz=A.GB[min(k,A.GB.length-1)],R={...U,first:{value:99+e.rose*72},rest:{value:new T.Matrix4().fromArray(h.M)}};r.matrixAutoUpdate=false;r.matrix.copy(R.rest.value);inn.add(r);
      under(part(r,{position:z,bP:z,q0:z,q1:z,q2:z,...A.still},A.few,skin(PETAL,FPETAL,{...R,L0:{value:L[0]},L1:{value:L[0]},L2:{value:L[1]},fly:{value:dot},pair:{value:0},far:{value:0},tight:{value:0},tile0:{value:e.rose*132},tiles:{value:new T.Vector2(36,24)}})));part(r,{position:gz,bP:gz,q0:gz,q1:gz,q2:gz,id:f1(A.gid),f0:ga,b0:gb,f1:ga,b1:gb,f2:ga,b2:gb},ix(few),skin(PART,FPART,{...R,teeth:{value:0}}))}
    const a=e.a*PI/180;items.push({o,late:((i*.618)%1)*.42+(e.rose!=null?0:.16),out:V(sin(a),0,cos(a)),ax:V(cos(a),0,-sin(a))})});
  // string: winds along its own length, then the knot and the ends
  const ng=head.groups.length,cord=g=>{const L=[];parts.forEach(([,n,m,w,h],j)=>{if(h==g){const I=[];mesh(I,at[j],n,m,w);L.push([part(all,AT,ix(I),M),n-1,m*6])}});return t=>L.forEach(([o,n,s],i)=>{const v=i?ss(.8,1,t):cl(t*1.2);o.visible=t>.001&&v>0;o.geometry.setDrawRange(0,Math.floor(v*n)*s)})},c1=cord(ng),c2=cord(ng+1);
  // paper: one sheet at every fold, each with its own light
  await pause();const[pn,pm]=folds,PP=[],PL=[];let last,ll;for(let i=0;i<ws.length;i++){const a=new Int32Array(pn*pm*3);for(let c=0;c<3;c++){const g=grid(pn,pm);for(let v=0;v<g.length;v++)a[v*3+c]=g[v]+(last?last[v*3+c]:0)}last=a;PP.push(f3(Float32Array.from(a,v=>v*q)))}for(let i=0;i<ws.length;i++)PL.push(sides(ll=f.light(pn*pm,ll),pn*pm));
  const pI=[],pz=PP.at(-1),[fz,bz]=PL.at(-1);mesh(pI,0,pn,pm,0);const pU={...U,W:{value:V(1,0,0)},Q:{value:V(0,0,0)},X:{value:V(0,0,0)},k:{value:0},teeth:{value:0},crisp:{value:1}},on='#define PAPER\n',sh=new Float32Array(pn*pm*2);for(let v=0;v<pn*pm;v++){sh[v*2]=v%pm*1.4;sh[v*2+1]=Math.floor(v/pm)*1.1}          // place on the sheet, about in cm
  const pap=part(all,{sh:new T.BufferAttribute(sh,2),position:pz,bP:pz,q0:pz,q1:pz,q2:pz,id:f1(new Float32Array(pn*pm).fill(675+parts.length)),f0:fz,b0:bz,f1:fz,b1:bz,f2:fz,b2:bz},ix(pI),skin(on+PART,on+FPART,pU));let wi=-1;const Q=new T.Quaternion,Q2=new T.Quaternion;all.visible=false;par.add(all);
  return{all,set(g,t,w,sl){all.visible=g>.004;if(!all.visible)return;for(const e of items){const u=cl((g-e.late*.75)/.62),k=1-ease(u);e.o.visible=u>.001;e.o.position.copy(tie).addScaledVector(e.out,k*30).addScaledVector(up,-k*k*8);Q.setFromAxisAngle(up,-k*1.5);Q2.setFromAxisAngle(e.ax,k*.9);e.o.quaternion.copy(Q).multiply(Q2)}
    c1(t);c2(ss(.86,1,w));pap.visible=w>.002;const x=lerp(ws[0],1,ss(.18,.95,w)),n=ws.length-1;let i=n-1;while(i>0&&x<ws[i])i--;if(i!=wi){wi=i;const h=pap.geometry;h.setAttribute('position',PP[i]);h.setAttribute('bP',PP[i+1]);h.setAttribute('f0',PL[i][0]);h.setAttribute('b0',PL[i][1]);h.setAttribute('f1',PL[i+1][0]);h.setAttribute('b1',PL[i+1][1])}
    wear(U,sl);const k=pU.k.value=cl((x-ws[i])/(ws[i+1]-ws[i])),e=U.X.value.z,wr=FR.wrap;pU.W.value.set(1-k,k,0);pU.Q.value.set(0,0,wr.pic&&wr.ids?wr.r:0);pU.X.value.set(0,0,x>.999?e:0);pU.crisp.value=1-ss(.85,1,w);const s=1-ss(0,.62,w);pap.position.set(-5*s,-62*s*s,3*s)}}}

/* ── the page's one stage */
const START=['a36','a50','a65','a80'],GOT={};                              // the rose opens through these as the page starts; the loading picture is the first of them, the others come right after the first live frame
async function stage(){const cv=q('#rose'),R=gl(cv);R.setClearColor(0,0);R.outputColorSpace=T.LinearSRGBColorSpace;const sc=new T.Scene,FR={},t14=Math.tan(14*PI/180),pics=async(n,...w)=>{const F=FR[n];await Promise.all([w.includes('l')&&!F.lit&&img('l-'+n).then(t=>{F.lit=t;R.initTexture(t)}),w.includes('p')&&!F.pic&&pic(n).then(t=>{F.pic=t;R.initTexture(t)})])};
  const[f,wall,first]=await Promise.all([open('m/r5.bin'),img('w'),pic(START[0]),...START.map(async n=>{GOT[n]={lit:await img('l-'+n)}})]);GOT[START[0]].pic=first;
  const names=['a03','a14','a24','a36','a50','a65','a80','a99','flat','bud','half','bun','tie','wrap'];names.forEach((n,i)=>{const F=new Frame(n,f.head.frames[n]);Object.assign(F,GOT[n]);F.tile=n=='flat'?-1:i;F.d=f.head.frames[n].d;F.box=f.head.frames[n].box;F.like=n=='tie'?'bun':'a80';FR[n]=F});for(const n of names)FR[n].near=FR[n].key<.4?FR.a36:FR.a80;                       // whose light to wear until its own is there
  const A=rose(f,sc,FR),HE=names.slice(0,9).map(n=>FR[n]),PK=HE.map(F=>F.key);let B=null;                 // there are more shapes than pictures
  // p: how open (2 = laid out), stems gathered, tied, wrapped, which stop, how far the camera really is, how far it seems, and what it looks at. The real distance is the one the pictures were made from; the lens does the rest
  const K=(n,D,p,x,y)=>{const{t,a,e,d}=f.head.frames[n];return{t,a,e,d:D,x,y,p:[...p,Math.log(d),Math.log(D),...t]}},land=[K('a80',16.9,[.8,0,0,0,0],.226,-.012),K('bud',21,[.03,0,0,0,1],.13,0),K('half',18.5,[.36,0,0,0,2],.16,.02),K('flat',59,[2,0,0,0,3],.165,.035),K('bun',62,[.8,1,0,0,4],.18,0),K('tie',23,[.8,1,1,0,5],.17,0),K('wrap',56,[.8,1,1,1,6],.19,.015)],
  port=[K('a80',22.5,[.8,0,0,0,0],.03,-.128),K('bud',31,[.03,0,0,0,1],0,-.10),K('half',27,[.36,0,0,0,2],0,-.10),K('flat',90,[2,0,0,0,3],0,-.10),K('bun',114,[.8,1,0,0,4],.045,-.195),K('tie',36,[.8,1,1,0,5],0,-.09),K('wrap',114,[.8,1,1,1,6],0,-.165)];
  const st={uo:.36,go:.8,intro:0,wait:1,D:V(0,0,0),vD:V(0,0,0),want:V(0,0,0),grab:null,still:0},hv={x:0,y:0},cap=q('#cap'),dir=V(0,0,0);let late=0;                    // late: how far the bunch has come in since it was loaded
  // which pictures the flower wears: those of the two keys it stands between, and near a stop the one made for that stop
  const worn=(o,u)=>{if(u>=4)return u<5?[[FR.bun,1-ease(u-4)],[FR.tie,ease(u-4)]]:[[FR.tie,1-ease(u-5)],[FR.wrap,ease(u-5)]];const s=Math.round(u),F=[0,FR.bud,FR.half,0,FR.bun][s],m=F?ease(cl(1-2*abs(u-s)))*cl(1-abs(o-F.key)/.18):0;let i=0;while(i<PK.length-2&&o>PK[i+1])i++;const k=cl((o-PK[i])/(PK[i+1]-PK[i])),L=[[HE[i],(1-m)*(1-k)],[HE[i+1],(1-m)*k]];if(m>0)L.push([F,m]);return L.filter(s=>s[1]>0)};
  const exact=(L,c,free)=>L.map(([F,w])=>[F,w,ss(.95,1,w)*free*(1-ss(.0015,.009,c.position.distanceTo(F.at)/F.d))]);let wallW,over;
  const S=rig({cv,sec:q('.story'),R,scene:sc,fov:28,ref:1.5,keys:{land,port},li:qa('#cap>li'),par:[.16,.10],near:2,far:320,tail:.5,update(p,{dt,f}){let[o,g,ti,w,u,d0,df,x0,y0,z0]=p;const hero=1-ss(.05,.42,f),C=S.cam;let move=false;
    C.position.set(x0,y0,z0).addScaledVector(dir.setFromMatrixColumn(C.matrixWorld,2),exp(d0));C.fov=Math.atan(t14*exp(df-d0)*(!S.port&&S.W/S.H<1.5?1.5*S.H/S.W:1))*360/PI;C.updateProjectionMatrix();C.updateMatrixWorld();
    if(abs(S.mx)+abs(S.my)>.001){move=true;if((st.still+=dt)>.35){const e=exp(-dt*3.2);S.mx*=e;S.my*=e}}                  // the rose follows the mouse a little and turns back to where its picture was taken
    if(st.intro<2.6){if(!st.wait){st.intro+=max(0,dt);move=true}st.uo=lerp(.36,st.go,ss(0,2.5,st.intro))}else{const e=1-exp(-dt*7);if(abs(st.go-st.uo)>.0008){st.uo+=(st.go-st.uo)*e;move=true}else st.uo=st.go}
    if(hero>0)o=lerp(o,st.uo,hero);
    // the petal under the finger follows it and springs back
    const D=st.D,vD=st.vD,s=150,c=st.grab?22:7.5;for(const x of['x','y','z']){vD[x]+=((st.want[x]-D[x])*s-vD[x]*c)*min(dt,.02);D[x]+=vD[x]*min(dt,.02)}if(!st.grab)st.want.multiplyScalar(exp(-dt*9));const en=D.lengthSq()+vD.lengthSq()*.01;if(en>2e-6)move=true;else D.set(0,0,0);A.U.D.value.copy(D).multiplyScalar(hero*lerp(.22,1,ss(.12,.62,st.uo)));          // petals that still lie tight give way less
    for(const n of names){const F=FR[n];if(F.pic&&F.ids&&F.r<1){F.r=min(1,F.r+dt*2.5);move=true}}
    const x=ss(1,1.9,o),gg=ss(.30,1,g),free=1-ss(.02,.2,D.length()*hero);let L=exact(worn(o,u),C,free);A.set(o,L);wallW.set(L,ss(.62,1,A.U.k.value));let top=L.reduce((a,b)=>b[2]>a[2]?b:a);A.green.position.set(0,-20*x,62*x);A.green.visible=x<.999;A.strip(ss(.25,.62,g));
    if(B){late=min(1,late+max(0,dt)/1.6);if(late<1)move=true;const G=min(gg,late),tt=ti*ss(.7,1,late),wt=w*ss(.75,1,late),v=cl(u-4,0,2),bs=v<1?[[FR.bun,1-ease(v)],[FR.tie,ease(v)],[FR.wrap,0]]:[[FR.bun,0],[FR.tie,1-ease(v-1)],[FR.wrap,ease(v-1)]];const E=exact(bs,C,G>.9999&&(v<.5||tt>.999)&&(v<1.5||wt>.999)?1:0);B.set(G,tt,wt,E);if(u>3.5)top=E.reduce((a,b)=>b[2]>a[2]?b:a)}else if(u>3.5)top=null;
    over(top?.[0].r>=1?top[0]:null,top?.[2]||0);
    cap.classList.toggle('wait',(o>1.03&&o<1.84)||(g>.14&&(g<.985||late<1))||(w>.01&&w<.94));                      // words come once nothing flies through their ground
    return move}});
  over=photo(sc);wallW=ground(sc,S.cam);wallW.U.S.value=wall;
  // what every picture can see: the same scene from the same place, painted with numbers
  const NI=LITE?768:1024,depth=new T.DepthTexture(NI,NI),snap=F=>{const rt=new T.WebGLRenderTarget(NI,NI,{format:T.RGFormat,minFilter:T.NearestFilter,magFilter:T.NearestFilter,generateMipmaps:false,depthTexture:depth}),b=F==FR.bun||F==FR.tie||F==FR.wrap,o=A.open,sl=[[F,1,0]],D=A.U.D.value.clone(),gp=A.green.position.clone(),keep=[];A.U.D.value.set(0,0,0);A.set(F.key,sl);A.green.position.set(0,0,0);A.green.visible=F!=FR.flat;A.strip(b?1:0);if(B){B.set(b?1:0,F==FR.bun?0:1,F==FR.wrap?1:0,[[FR.bun,1,0],[FR.tie,0,0],[FR.wrap,0,0]])}
    sc.traverse(m=>{if(!m.isMesh)return;keep.push([m,m.material,m.visible]);if(m.material.userData.id)m.material=m.material.userData.id;else m.visible=false});R.setRenderTarget(rt);R.setClearColor(0,1);R.clear();R.render(sc,F.cam);R.setRenderTarget(null);R.setClearColor(0,0);for(const[m,a,v]of keep){m.material=a;m.visible=v}A.U.D.value.copy(D);A.green.position.copy(gp);F.ids=rt.texture;F.r=0;S.kick()};
  /* one action: take hold of a petal. Pull it outwards and the rose opens, push it in and it closes */
  const at=e=>{const r=cv.getBoundingClientRect();return[(e.clientX-r.left)/r.width*2-1,1-(e.clientY-r.top)/r.height*2]},mid=V(0,0,0),rt=V(0,0,0),upv=V(0,0,0),wide=()=>2*Math.tan(S.cam.fov*PI/360)*S.cam.position.distanceTo(mid.set(0,1.2,0))/S.H,centre=()=>{mid.set(0,1.6,0).project(S.cam);return mid},inHero=()=>S.f<.3;
  const axes=()=>{rt.setFromMatrixColumn(S.cam.matrixWorld,0);upv.setFromMatrixColumn(S.cam.matrixWorld,1)},HK=PK.filter(k=>k<=1),
  // let go: it moves on to the next state there is a picture of, in the direction it was going
  rest=(v,o)=>{const near=HK.reduce((a,b)=>abs(b-v)<abs(a-v)?b:a);return v>o+.03?HK.find(k=>k>=v-.03)??1:v<o-.03?HK.findLast(k=>k<=v+.03)??HK[0]:near};
  cv.addEventListener('pointerdown',e=>{if(!inHero())return;const[x,y]=at(e),h=A.hit(S.cam,x,y);centre();const gx=(x-mid.x)*S.W,gy=-(y-mid.y)*S.H,l=hypot(gx,gy)||1;st.grab={x:e.clientX,y:e.clientY,o:st.go,gx:gx/l,gy:gy/l,h};st.intro=9;if(h){A.U.H.value.copy(h.at);A.U.gid.value=h.id}try{cv.setPointerCapture(e.pointerId)}catch{}cv.classList.add('held');S.kick()});
  cv.addEventListener('pointermove',e=>{st.still=0;if(!inHero())return;const g=st.grab;axes();const k=wide();if(g){const dx=e.clientX-g.x,dy=e.clientY-g.y,far=(dx*g.gx+dy*g.gy)/(min(S.W,S.H)*.42);st.go=cl(g.o+far,.03,1);q('#open').dataset.on=st.go>.5?1:0;label();if(g.h){const m=hypot(dx,dy)*k,z=m?1.5*(1-exp(-m/1.5))/m:0;st.want.set(0,0,0).addScaledVector(rt,dx*k*z).addScaledVector(upv,-dy*k*z)}S.kick();return}
    if(e.pointerType!='mouse'||RM)return;const vx=e.clientX-hv.x,vy=e.clientY-hv.y;hv.x=e.clientX;hv.y=e.clientY;if(hypot(vx,vy)>120)return;const[x,y]=at(e),h=A.hit(S.cam,x,y);cv.classList.toggle('over',!!h);if(h){A.U.H.value.lerp(h.at,st.D.lengthSq()>.001?.4:1);A.U.gid.value=-1;const m=min(.55,hypot(vx,vy)*k*.55),l=hypot(vx,vy)||1;st.want.addScaledVector(rt,vx/l*m*.35).addScaledVector(upv,-vy/l*m*.35).clampLength(0,.5);S.kick()}});
  for(const n of['pointerup','pointercancel'])cv.addEventListener(n,()=>{if(st.grab){st.go=rest(st.go,st.grab.o);label()}st.grab=null;st.want.set(0,0,0);cv.classList.remove('held');S.kick()});
  const bt=q('#open'),label=()=>{bt.textContent=st.go>.5?bt.dataset.shut:bt.dataset.open};bt.addEventListener('click',()=>{st.intro=9;st.go=st.go>.5?.03:1;label();S.kick()});
  S.start();snap(FR.a36);FR.a36.r=1;window.__S={S,A,R,FR,land,port,KEY:A.KEY,st,tail:.5,wall:wallW,snap,get B(){return B}};
  // then the pictures it opens through, and it opens; then the others, nearest first; the rest of the bunch once it has opened, or as soon as somebody scrolls on
  (async()=>{const L=['a99','a03','bud','half','a24','a14','flat'];await Promise.allSettled(START.slice(1).map(n=>pics(n,'p')));for(const n of START.slice(1))if(FR[n].pic){await pause();snap(FR[n]);FR[n].r=1}st.wait=0;S.kick();img('w-flat').then(t=>{wallW.U.F.value=t;S.kick()},()=>{});await Promise.allSettled(L.map(n=>pics(n,'l')));for(const n of L){try{await pics(n,'p');await pause();snap(FR[n]);await pause()}catch(e){console.warn(n,e)}}})();
  if(!RM){let on;const go=async()=>{if(on)return;on=1;const[b,l0,l1]=await Promise.all([open('m/b5.bin'),img('bl-bun'),img('bl-wrap'),pics('bun','l','p'),pics('tie','p'),pics('wrap','l','p')]);FR.tie.lit=FR.bun.lit;await pause();const n=await bunch(b,A,sc,FR,[l0,l1]);await pause();n.set(1,1,1,[[FR.bun,1,0],[FR.tie,0,0],[FR.wrap,0,0]]);n.all.visible=false;await R.compileAsync(sc,S.cam);B=n;for(const n of['bun','tie','wrap']){await pause();snap(FR[n])}S.kick()},get=()=>go().catch(e=>{console.warn(e);late=1;S.kick()});setTimeout(get,2600);addEventListener('scroll',()=>{if(S.f>.5)get()},{passive:true})}}
const can=()=>{try{return!!document.createElement('canvas').getContext('webgl2')}catch{return false}};if(RM||!can()||!window.DecompressionStream)document.documentElement.classList.add('no3d');else boot(stage);
