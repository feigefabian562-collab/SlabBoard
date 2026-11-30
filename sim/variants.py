# V11-Varianten: Push-Pull, Vapor Chamber, Kupferlamellen (Erweiterung von thermal_sim.py)
import importlib.util,sys,io,contextlib,copy,math,os
_d=os.path.dirname(os.path.abspath(__file__)); sys.argv=['x','/dev/null']
spec=importlib.util.spec_from_file_location('t',os.path.join(_d,'thermal_sim.py')); t=importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(t)
def fan_pp(name,n,speed=1.0,stages=1):
    q,p,*_=t.FANS[name]; Qm=n*q/3600*speed*t.DERATE; Pm=stages*p*9.80665*speed**2*t.DERATE
    return (lambda Q: Pm*(1-Q/Qm)), Qm
def operate(dev,speed=1.0):
    pf,Qm=fan_pp(dev["fan"],dev["nfan"],speed,dev.get("stages",1)); lo,hi=1e-6,Qm*0.999
    for _ in range(80):
        mid=(lo+hi)/2; dp,*_=t.stack(mid,**dev["stack"])
        if dp<pf(mid): lo=mid
        else: hi=mid
    Q=lo; dp,G,info=t.stack(Q,**dev["stack"]); return Q,dp,G,info
t.operate=operate
def mk(nfan,stages,W,pitch,t_,h,L,chain=0.045,byp=0.15,fan="NF-A6x25 PWM",k=t.K_AL,pre=0.0):
    n=int(W/pitch); return dict(fan=fan,nfan=nfan,stages=stages,stack=dict(nfin=n,t=t_,gap=pitch-t_,h=h,L=L,k_fin=k,grille_area=nfan*(0.0025 if '6x25' in fan else 0.0011)),R_chain=chain,bypass=byp,preheat=pre)
def report(name,d,P,lim):
    a=[round(t.junction(d,P,T)[0],1) for T in (25,30)]; m=round(t.max_power(d,30.0,lim)); m25=round(t.max_power(d,25.0,lim))
    s_ok=None
    for s in [x/100 for x in range(30,101,5)]:
        if t.junction(d,P,30.0,s)[0]<lim: s_ok=s; break
    nz=round(t.FANS[d["fan"]][3]+50*math.log10(s_ok or 1)+10*math.log10(d["nfan"]*d.get("stages",1)),1)
    return dict(Geraet=name,P=P,Tj25=a[0],Tj30=a[1],Pmax25=m25,Pmax30=m,Drehzahl=s_ok,Laerm=nz)
