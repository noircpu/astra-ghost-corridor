// Offline CPU diagnostic for hosts without a Vork render adapter.
// Inputs: Vork-evaluated animation, scene meshes, light energies, shader parameters.
// This uses approximate radiometry and does not implement Vork transport or OIDN.
#include <cmath>
#include <algorithm>
#include <vector>
#include <thread>
#include <atomic>
#include <cstdint>
using namespace std;
using F=float;
struct V {
    F x,y,z;
    F& operator[](int i){return (&x)[i];}
    V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
    V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
    V operator*(F a)const{return {x*a,y*a,z*a};}
    V operator*(V a)const{return {x*a.x,y*a.y,z*a.z};}
};
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
F dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V unit(V a){return a*(1/sqrtf(max(1e-25f,dot(a,a))));}
F sat(F a){return clamp(a,0.f,1.f);}
F smooth(F a,F b,F x){F t=sat((x-a)/(b-a));return t*t*(3-2*t);}
template<class T>T mix(T a,T b,F x){return a+(b-a)*x;}
F frac(F a){return a-floorf(a);}
using U=uint32_t;
F hash3(int x,int y,int z){
    U v=U(x)*1597334677u ^ U(y)*3812015801u ^ U(z)*2798796415u ^ 1974u;
    v=(v^(v>>16))*2246822519u; v=(v^(v>>13))*3266489917u;
    return float(v^(v>>16))*(1./4294967296.);
}
F noise(V p){
    int x=floorf(p.x),y=floorf(p.y),z=floorf(p.z);
    F u=smooth(0,1,frac(p.x)),v=smooth(0,1,frac(p.y)),w=smooth(0,1,frac(p.z)),a[2];
    for(int i=0;i<2;i++)a[i]=mix(mix(hash3(x,y,z+i),hash3(x+1,y,z+i),u),mix(hash3(x,y+1,z+i),hash3(x+1,y+1,z+i),u),v);
    return mix(a[0],a[1],w);
}
F wear(V p){return .52*noise(p)+.27*noise(p*2.19)+.14*noise(p*4.31)+.07*noise(p*9.13);}
thread_local U rng;
F rnd(){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return F(rng)*2.32830644e-10f;}
struct Vertex{V p,n,rest;};
struct Tri{int a,b,c,m;};
struct Mat{V c;F rough,metal,kind;};
struct Hit{F d;int i=-1;F u,v;};
struct Box{
    V lo={1e5,1e5,1e5},hi={-1e5,-1e5,-1e5};int at,n,next;
    void grow(V p){for(int i=0;i<3;i++){lo[i]=min(lo[i],p[i]);hi[i]=max(hi[i],p[i]);}}
    bool meets(V p,V inv,F dist)const{
        V l=(lo-p)*inv,h=(hi-p)*inv;
        return max(max(min(l.x,h.x),min(l.y,h.y)),max(0.f,min(l.z,h.z)))<=min(min(max(l.x,h.x),max(l.y,h.y)),min(dist,max(l.z,h.z)));
    }
};
struct Tree{
    vector<Box> b;vector<Tri> t;Vertex* v;
    int build(int a,int n){
        Box x,c;
        for(int i=a;i<a+n;i++){
            Tri j=t[i];V p=v[j.a].p,q=v[j.b].p,r=v[j.c].p;
            x.grow(p);x.grow(q);x.grow(r);c.grow(p+q+r);
        }
        int id=b.size();b.push_back(x);
        if(n>6){
            V w=c.hi-c.lo;int k=w.x>w.z?(w.x>w.y?0:1):(w.z>w.y?2:1);
            auto mid=[&](Tri i){return v[i.a].p[k]+v[i.b].p[k]+v[i.c].p[k];};
            F pivot=(c.hi[k]+c.lo[k])*.5f;
            int h=partition(t.begin()+a,t.begin()+a+n,[&](Tri i){return mid(i)<pivot;})-t.begin()-a;
            if(h==0||h==n)h=n/2;
            build(a,h);build(a+h,n-h);n=0;
        }
        b[id].at=a;b[id].n=n;b[id].next=b.size();return id;
    }
    void load(Vertex* vv,Tri* tt,int n){
        v=vv;t.assign(tt,tt+n);b.clear();if(n)build(0,n);
    }
    Hit ray(V p,V d,F far=100,bool shadow=false)const{
        V inv={1/d.x,1/d.y,1/d.z};Hit h{far};
        for(int i=0;i<b.size();){
            const auto& node=b[i];
            if(!node.meets(p,inv,h.d)){i=node.next;continue;}
            ++i;
            for(int j=node.at;j<node.at+node.n;j++){
                auto tr=t[j];V a=v[tr.a].p,e=v[tr.b].p-a,f=v[tr.c].p-a,s=p-a,r=cross(d,f);
                F det=dot(e,r);if(fabsf(det)<1e-15f)continue;
                F u=dot(s,r)/det;if(u<0||u>1)continue;
                V q=cross(s,e);F w=dot(d,q)/det;if(w<0||u+w>1)continue;
                F z=dot(f,q)/det;
                if(z>.000006f&&z<h.d){h={z,j,u,w};if(shadow)return h;}
            }
        }
        return h;
    }
}setTree,actor;
Mat* mats;
F* lights;int frame;
V cool={.76,1,.91};
constexpr F pi=3.14159265f;
V trace(V o,V d,int depth=0){
    Hit h=actor.ray(o,d);Hit a=setTree.ray(o,d,h.d);
    const Tree &tree=a.i>=0?setTree:actor;
    if(a.i>=0)h=a;
    if(h.i<0)return {};
    Tri t=tree.t[h.i];Vertex va=tree.v[t.a],vb=tree.v[t.b],vc=tree.v[t.c];
    auto interp=[&](V a,V b,V c){return a*(1-h.u-h.v)+b*h.u+c*h.v;};
    V p=o+d*h.d,q=interp(va.rest,vb.rest,vc.rest),n=unit(interp(va.n,vb.n,vc.n));
    if(dot(n,d)>0)n=n*(-1);
    Mat m=mats[t.m];int k=m.kind;V c=m.c;F r=m.rough;
    if(k>=10)return cool*(lights[k-10]*6.8f/2.85f);
    if(k>=0&&k<=2){
        F g=wear(p*4),s=noise(p*167),b=wear(p*V{10,.81,12});
        if(k<2){
            F size=k?.15f:.30f,x=(k?p.z:p.x)/size,y=(k?p.y:p.z)/size+.67;
            F u=frac(x+.5)-.5,v=frac(y+.5)-.5,body=smooth(.003,.012,min(abs(u),abs(v)));
            c=c*((.74+.28*g+.18*hash3(floor(x),floor(y),7)+.09*s)*(.26+.74*body));
            if(!k){
                F wet=smooth(.32,.56,wear(p*V{2.7,1,1.2})+.13*s)*smooth(0,1,-p.z)*(1-smooth(16,19,-p.z));
                F crack=(1-smooth(0,.012,abs(g-.46f)))*smooth(.61,.74,b);
                r=mix(.45f+.15f*s,.08f+.14f*g,wet)+.13*(1-body);
                c=c*(1-.26*wet-.34*crack);
                n=unit(n+V{.12f*crack+.012f*(s-.5f),0,.021f*(g-.5f)}+V{copysignf(-.12f,-u)*(1-smooth(.001,.019,abs(u))),0,copysignf(-.12f,-v)*(1-smooth(.001,.019,abs(v)))});
            }else{
                c=c*(1-.33*b-.42*(1-smooth(.09,.49,p.y+.14*g)));
                r=.23+.15*g+.22*(1-body);
            }
        }else{
            F paint=smooth(.032,.057,g+.19*s+.23*b-.58);
            c=c*((.55+.49*paint+.19*s)*(1-.46*b))*mix(V{.8,.73,.61},V{1,1,1},paint);
            r=mix(.91f,.43f,paint);n=unit(n+V{0,s-.5f,b-.54f}*.08);
        }
    }else if(k==3){
        F b=wear(q*V{32,5,32});F f=smooth(.05,.37,q.y-.08*b);
        c=mix(V{.129,.121,.1},c,f)*(.64+.63*b+.08*noise(q*440));r=.35+.45*f;
    }else if(k==4){
        F rad=hypotf(q.x,q.y),ang=atan2f(q.y,q.x),b=wear({61*ang,rad*960,3});
        V iris=V{.26,.36,.4}*((.49+b)*(.88+.12*sin(ang*97+rad*4000))*(1-.78*smooth(.0052,.00595,rad)));
        iris=mix(V{.001,.0015,.002},iris,smooth(.00385,.00407,rad+.00022*(b-.5)));
        c=mix(iris,mix(V{.19,.079,.054},V{.54,.57,.55},smooth(-.014,-.009,q.x)),smooth(.00596,.0063,rad));r=.02;
    }else if(k==5){
        F bruise=1-smooth(.008,.021,hypotf(q.x*.72,q.y)),s=noise(q*1800);
        c=c*mix(V{1,1,1},V{.23,.15,.18},bruise)*(.42+.83*wear(q*151)+.21*s);r=.41+.14*s;
        n=unit(n+V{s-.5f,noise(q*1520)-.5f,0}*.21);
    }else if(k==6){
        F s=noise(q*V{5300,72,290});c=c*(.43+.98*s);r=.25+.1*s;n=unit(n+V{(s-.5f)*.25f,0,0});
    }
    V color={};F ambient=0,air=0;
    F nv=sat(-dot(n,d));
    V start=p+n*.000027;
    for(int i=0;i<7;i++){
        F e=lights[i];if(e<=0)continue;
        V l={.25f*(rnd()-.5f)-p.x,2.743f-p.y,-1.f-i*3.2f+1.15f*(rnd()-.5f)-p.z};
        F l2=dot(l,l);
        if(l2>115){ambient+=.00143f*e/(1+.36f*l.z*l.z)*expf(-.52f*(sqrtf(l2)-10.6f));continue;}
        ambient+=.00143f*e/(1+.36f*l.z*l.z);
        l=unit(l);F nl=dot(n,l);if(nl<=0||l.y<=0)continue;
        if(actor.ray(start,l,sqrtf(l2)-.0002,true).i>=0||setTree.ray(start,l,sqrtf(l2)-.0002,true).i>=0)continue;
        V bsdf=c*((1-m.metal)/pi);
        if(k!=0&&k!=4){
            V half=unit(l-d);F nh=sat(dot(n,half)),a=r*r;
            F gg=(nh*nh*(a*a-1)+1);F D=a*a/(pi*gg*gg);
            F g=a*.5f;
            F spec=.25f*D/((nv*(1-g)+g)*(nl*(1-g)+g));
            F fres=.04+.96*powf(1-sat(dot(l,half)),5);
            bsdf=bsdf+mix(V{fres,fres,fres},c,m.metal)*spec;
        }
        color=color+bsdf*cool*(nl*l.y*e/(pi*l2));
    }
    color=color+c*cool*ambient;
    if(!depth&&(k==0||k==4)){
        V rd=d+n*(2*nv);F spread=r*r*sqrtf(-logf(.001f+.999f*rnd()));
        rd=unit(rd+V{rnd()-.5f,rnd()-.5f,rnd()-.5f}*spread*3);
        if(dot(rd,n)>0)color=color+trace(start,rd,1)*(.039+.961*powf(1-nv,5));
    }
    if(!depth&&p.y<.35&&d.y<0){
        F len=min(h.d,(.31f-p.y)/-d.y);V s=p-d*(.47f*len);s.z-=frame*.15/24;
        F m=.5+.21*sin(dot(s,{4.2,11,3.8})+1.974+sin(s.z*3.1))+.16*sin(dot(s,{-6.4,14,1.7})+.45)+.13*cos(dot(s,{11,28,-5.6}));
        air=1-expf(-max(0.f,len)*.059f*(.12f+.88f*m));
        color=mix(color,cool*(ambient*3.3),air);
    }
    return color;
}
F agx(F a){
    F x=sat((log2f(max(a,.0000001f))+12.47393f)/16.5f);
    return sat((((((15.5f*x-40.14f)*x+31.96f)*x-6.868f)*x+.4298f)*x+.1191f)*x-.00232f);
}
extern "C" void loadset(Vertex* v,Tri* t,int count,Mat* m){setTree.load(v,t,count);mats=m;}
extern "C" void draw(Vertex* v,Tri* t,int count,F* energies,int f,V* camera,int w,int h,int spp,unsigned char* image){
    frame=f;lights=energies;actor.load(v,t,count);
    atomic<int> row(0);vector<thread> pool;
    for(int j=0;j<min(12u,max(2u,thread::hardware_concurrency()));j++)pool.emplace_back([&]{
        while(1){
            int y=row++;if(y>=h)break;
            for(int x=0;x<w;x++){
                rng=1974u+U(x+y*w)*12829u+U(f)*78391u;
                V rgb={};
                for(int i=0;i<spp;i++){
                    F u=(x+rnd()-w*.5f)*36/(35*w),b=(h*.5f-y-rnd())*36/(35*w);
                    V d=camera[0]*u+camera[1]*b-camera[2],p=camera[3];
                    if(f>=212){
                        F angle=rnd()*2*pi,r=sqrtf(rnd())*.003125f;
                        V off=(camera[0]*cosf(angle)+camera[1]*sinf(angle))*r;p=p+off;
                        d=d-off*(1/(.32f-(f-212)*.05f/11));
                    }
                    rgb=rgb+trace(p,unit(d));
                }
                rgb=rgb*(1.f/spp);
                F u=2.f*x/w-1,b=2.f*y/h-1,Y=dot(rgb,{.2126,.7152,.0722});
                F gain=mix(mix(1.f,6.4f,smooth(4.86,5.22,f/24.f)),4.4f,smooth(8.38,8.74,f/24.f));
                F e=gain*Y;F lift=gain*(1+.016/(.0038+e)+.0021/(.000002+e))*mix(1.f,.84f,smooth(.021,.08,e));
                rgb=rgb*V{.85,1,1.04}*(lift*(1-.075*(u*u+b*b)));
                F grain=.02*(2*rnd()-1)*min(.42f,sqrtf(Y*lift)*.64f);
                for(int j=0;j<3;j++)image[3*(y*w+x)+j]=roundf(255*agx(.91f*rgb[j]+.09f*Y*lift+grain));
            }
        }
    });
    for(auto& t:pool)t.join();
}
