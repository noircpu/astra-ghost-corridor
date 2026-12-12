import vork;
struct Inputs { int kind=0; float3 tint=float3(0.35); float rough=0.5; };
float code(int3 cell){
    uint v=uint(cell.x)*1597334677u ^ uint(cell.y)*3812015801u ^ uint(cell.z)*2798796415u ^ 1974u;
    v=(v^(v>>16))*2246822519u; v=(v^(v>>13))*3266489917u;
    return float(v^(v>>16))*(1./4294967296.);
}
float noise3(float3 p){
    int3 b=int3(floor(p)); float3 q=frac(p); q=q*q*(3.-2.*q);
    float2 v;
    for(int k=0;k<2;k++){
        int3 t=b+int3(0,0,k);
        v[k]=lerp(lerp(code(t),code(t+int3(1,0,0)),q.x),
          lerp(code(t+int3(0,1,0)),code(t+int3(1,1,0)),q.x),q.y);
    }
    return lerp(v.x,v.y,q.z);
}
float wear(float3 p){
    return .52*noise3(p)+.27*noise3(p*2.19)+.14*noise3(p*4.31)+.07*noise3(p*9.13);
}
Closure surface(ShadingContext ctx, Inputs a) {
    Closure c={};
    float3 p=ctx.rest_position;
    float3 col=a.tint;
    float r=a.rough;
    float3 bump=0.;
    if(a.kind<=2){
        p=ctx.POSITION;
        float2 uv=a.kind==0?p.xz:p.zy;
        float n=wear(p*4.);
        float speck=noise3(p*167.);
        float stain=wear(p*float3(10.,.81,12.));
        if(a.kind<2){
            float stepSize=a.kind==0?.3:.15;
            float2 g=uv/stepSize+float2(.0,.67);
            float2 seam=frac(g+.5)-.5;
            float line=min(abs(seam.x),abs(seam.y));
            float body=smoothstep(.003,.012,line);
            float tile=code(int3(int2(floor(g)),7));
            col*= (.74+.28*n+.18*tile+.09*speck)*lerp(.26,1.,body);
            float2 edge=sign(seam)*(1.-smoothstep(.001,.019,abs(seam)))*.12;
            if(a.kind==0){
                float wet=smoothstep(.32,.56,wear(p*float3(2.7,1.,1.2))+.13*speck)*smoothstep(0.,1.,-p.z)*(1.-smoothstep(16.,19.,-p.z));
                float crack=(1.-smoothstep(.0,.012,abs(n-.46)))*smoothstep(.61,.74,stain);
                r=lerp(.45+.15*speck,.08+.14*n,wet)+.13*(1.-body);
                col*=1.-.26*wet-.34*crack;
                bump=float3(-edge.x+.12*crack+.012*(speck-.5),0.,-edge.y+.021*(n-.5));
            } else {
                col*=1.-.33*stain-.42*(1.-smoothstep(.09,.49,p.y+.14*n));
                r=.23+.15*n+.22*(1.-body);
                bump=float3(0.,-edge.y,-edge.x);
            }
        }else{
            float d=n+.19*speck+.23*stain-.58;
            float paint=smoothstep(.032,.057,d);
            col*= (.55+.49*paint+.19*speck)*(1.-.46*stain);
            col=lerp(col,col*float3(.8,.73,.61),1.-paint);
            r=lerp(.91,.43,paint);
            bump=float3(0.,speck-.5,stain-.54)*(.08+.39*(1.-smoothstep(.0,.036,abs(d-.044))));
        }
    }else if(a.kind==3){
        float n=wear(p*float3(32.,5.,32.));
        float clean=smoothstep(.05,.37,p.y-.08*n);
        col=lerp(float3(.129,.121,.1),col,clean)*(.64+.63*n+.08*noise3(p*440.));
        r=lerp(.35,.8,clean);
    }else if(a.kind==4){
        float2 xy=p.xy;
        float rad=length(xy);
        float angle=atan2(xy.y,xy.x);
        float fibres=wear(float3(61.*angle,rad*960.,3.));
        float3 iris=float3(.26,.36,.4)*(.49+fibres)*(.88+.12*sin(angle*97.+rad*4000.));
        iris*=1.-.78*smoothstep(.0052,.00595,rad);
        iris=lerp(float3(.001,.0015,.002),iris,smoothstep(.00385,.00407,rad+.00022*(fibres-.5)));
        float3 white=lerp(float3(.54,.57,.55),float3(.19,.079,.054),1.-smoothstep(-.014,-.009,xy.x));
        col=lerp(iris,white,smoothstep(.00596,.0063,rad));
        r=.02; c.specular_ior=1.38; c.coat_ior=1.38; c.coat_roughness=.02; c.coat_weight=1.;
    }else if(a.kind==5){
        float bruise=1.-smoothstep(.008,.021,length(p.xy*float2(.72,1.)));
        float pores=noise3(p*1800.);
        col*=lerp(float3(1.),float3(.23,.15,.18),bruise)*(.42+.83*wear(p*151.)+.21*pores);
        r=.41+.14*pores;
        bump=float3(pores-.5,noise3(p*1520.)-.5,0.)*.21;
    }else{
        float strands=noise3(p*float3(5300.,72.,290.));
        col*=.43+.98*strands;
        r=.25+.1*strands;
        bump=float3((strands-.5)*.25,0.,0.);
    }
    c.geometry_normal=normalize(ctx.NORMAL+bump);
    c.base_color=col;
    c.specular_roughness=r;
    return c;
}
