import vork;
struct Inputs {float grain=.02; float falloff=.15;};
float4 composite(CompositeContext ctx, Inputs a){
    float4 src=compositor_sample(ctx.uv);
    uint2 px=uint2(ctx.uv*ctx.size);
    uint h=(px.x*1597334677u ^ px.y*3812015801u ^ (ctx.frame+1974u)*123456791u);
    h=(h^(h>>16))*2246822519u; h=(h^(h>>13))*3266489917u;
    float g=float(h^(h>>16))/2147483648.-1.;
    float2 q=2.*ctx.uv-1.;
    float v=1.-a.falloff*.5*dot(q,q);
    float3 rgb=max(src.rgb,0.);
    float y=dot(rgb,float3(.2126,.7152,.0722));
    // Print down the diffuse whites, open the toe for the last practical.
    float only=smoothstep(4.86,5.22,ctx.time);
    float macro=smoothstep(8.38,8.74,ctx.time);
    float push=lerp(1.,6.4,only);
    push=lerp(push,4.4,macro);
    float e=y*push;
    float lift=push*(1.+.016/(.0038+e)+.0021/(.000002+e));
    lift*=lerp(1.,.84,smoothstep(.021,.08,e));
    rgb*=lift*float3(.85,1.,1.04)*v;
    rgb+=a.grain*g*min(.42,sqrt(y*lift)*.64);
    return float4(max(rgb,0.),src.a);
}
