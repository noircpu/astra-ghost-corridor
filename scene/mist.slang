import vork;
struct Inputs {float density=.059;};
MediumCoefficients medium(MediumContext ctx,Inputs a){
    MediumCoefficients m={};
    float3 p=ctx.world_position;
    p.z-=.15*ctx.time;
    float n=.5+.21*sin(dot(p,float3(4.2,11.,3.8))+1.974+sin(p.z*3.1))
         +.16*sin(dot(p,float3(-6.4,14.,1.7))+.45)+.13*cos(dot(p,float3(11.,28.,-5.6)));
    m.scattering=float3(.74,.89,.91)*a.density*(.12+.88*n)*(1.-smoothstep(.22,.35,p.y));
    m.anisotropy=.17;
    return m;
}
