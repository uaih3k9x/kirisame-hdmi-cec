"""Plane stress, small strain, quadratic triangles. Units mm, N, MPa.
Run with numpy and scipy. Geometry is the nominal smooth PA12 profile.
"""
import numpy as np
from scipy.spatial import Delaunay, cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
import pa12 as g

E, NU = 1650., .38
D = E/(1-NU**2)*np.array([[1,NU,0],[NU,1,0],[0,0,(1-NU)/2]])
floor = g.BASE-9.30
tip, r = g.TIP_X, g.TIP_RADIUS
top, root, R = g.ARM_TOP, g.ROOT, g.FILLET
cap = g.BASE-g.PCB/2+g.PRELOAD-r
center = 22.

def grid(h, thickness):
    low = top-thickness
    # Counterclockwise half outline, mirrored about the shared pier.
    points = []
    def line(a,b):
        points.extend(np.linspace(a,b,int(np.ceil(np.linalg.norm(np.subtract(a,b))/h)),endpoint=False))
    def arc(x,y,rad,a,b):
        n = 2*int(np.ceil(rad*abs(b-a)/(2*h)))
        for theta in np.linspace(a,b,n,endpoint=False):
            points.append((x+rad*np.cos(theta),y+rad*np.sin(theta)))
    line((tip-r,low),(root-R,low))
    arc(root-R,low-R,R,np.pi/2,0)
    line((root,low-R),(root,floor))
    line((root,floor),(center,floor))
    points.append((center,floor))
    left = len(points)
    line((center,top),(tip+r,top))
    line((tip+r,top),(tip+r,cap))
    arc(tip,cap,r,0,np.pi)
    line((tip-r,cap),(tip-r,low))
    p = np.array(points)
    p = np.vstack([p[:left],(44,0)+p[left-2::-1]*(-1,1),
                   (44,0)+p[:left:-1]*(-1,1),p[left:]])
    n = len(p)
    x,z = np.mgrid[tip-r:44-tip+r:h,floor:cap+r:h].reshape(2,-1)
    def inside(x,z):
        u = np.minimum(x,44-x)
        fillet = low-R+np.sqrt(np.maximum(0,R**2-(u-root+R)**2))
        bottom = np.where(u>=root,floor,np.where(u<=root-R,low,fillet))
        roof = np.where(u<=tip+r,cap+np.sqrt(np.maximum(0,r*r-(u-tip)**2)),top)
        return (z>=bottom)&(z<=roof)
    q = np.c_[x,z]
    p = np.vstack([p,q[inside(x,z)&(cKDTree(p).query(q)[0]>.68*h)]])
    t = Delaunay(p).simplices
    t = t[inside(*p[t].mean(1).T)]
    e = np.stack([t,np.roll(t,-1,axis=1)],axis=2).reshape(-1,2)
    edges,idx,count = np.unique(np.sort(e,axis=1),axis=0,return_inverse=True,return_counts=True)
    boundary = edges[count==1]
    assert len(boundary)==n and np.all(np.isin(np.diff(boundary).ravel(),[1,n-1]))
    return np.vstack([p,p[edges].mean(1)]),np.c_[t,len(p)+idx.reshape(-1,3)]

def solve(h, thickness=1.30):
    p,t = grid(h,thickness)
    v = p[t[:,:3]]
    J = np.concatenate([np.ones((*v.shape[:2],1)),v],axis=2)
    A = np.linalg.det(J)/2
    assert A.min()>0
    G = np.linalg.inv(J)[:,1:,:]
    def strain(L):
        # Derivatives of six quadratic shape functions in area coordinates.
        a = G*(4*L-1)
        b = 4*(G*np.roll(L,-1)+np.roll(G,-1,axis=2)*L)
        B = np.zeros((len(t),3,12))
        B[:,0,::2],B[:,1,1::2] = np.concatenate([a,b],axis=2).transpose(1,0,2)
        B[:,2,::2],B[:,2,1::2] = B[:,1,1::2],B[:,0,::2]
        return B
    k = 0
    for L in (1-np.eye(3))/2:
        B = strain(L)
        k += B.transpose(0,2,1)@D@B
    k *= (A*g.ARM_WIDTH/3)[:,None,None]
    dof = (t[:,:,None]*2+[0,1]).reshape(-1,12)
    K = coo_matrix((k.ravel(),(np.repeat(dof,12,axis=1).ravel(),np.tile(dof,12).ravel())),
                   shape=(p.size,p.size)).tocsc()
    free = np.repeat(p[:,1]>floor+1e-7,2)
    F = np.zeros((p.size,2))
    for i,x in enumerate((tip,44-tip)):
        j = np.argmin(np.linalg.norm(p-[x,cap+r],axis=1))
        assert abs(p[j,1]-cap-r)<1e-6
        F[2*j+1,i] = -1
    U = np.zeros_like(F)
    lu = splu(K[free][:,free])
    U[free] = lu.solve(F[free])
    C = F.T@U
    assert np.max(abs((K@U-F)[free]))<1e-7
    assert np.allclose(C,C.T)
    print(f'h={h} t={thickness} nodes={len(p)} T6={len(t)}')
    # Sample all 3 vertices and midpoints without nodal averaging.
    samples = np.vstack([np.eye(3),(1-np.eye(3))/2])
    S = np.array([D@strain(L)@U[dof] for L in samples])
    x,z = p[t.T].transpose(2,0,1)
    region = (np.minimum(x,44-x)>=root-R-2)&(z>=top-thickness-R-.5)
    stop = (np.abs(p[:,1]-top+thickness)<1e-6)&(np.minimum(p[:,0],44-p[:,0])<=tip+.9)
    for delta in ([.1,.1],[.7,.7],[1.3,1.3],[1.3,.1]):
        f = np.linalg.solve(C,delta)
        if f.min()<0:
            j = np.argmax(delta)
            f[:] = 0
            f[j] = delta[j]/C[j,j]
        u = (U@f).reshape(-1,2)
        assert np.all(C@f>=np.array(delta)-1e-8)
        sx,sz,tau = (S@f).transpose(2,0,1)
        m = .5*(sx+sz)
        d = np.hypot(.5*(sx-sz),tau)
        tensile = m+d
        vm = np.sqrt(m*m+3*d*d)
        eps = (tensile-NU*(m-d))/E
        def peak(a):
            j = np.unravel_index(np.argmax(np.where(region,a,-np.inf)),a.shape)
            return f'{a[j]:.3f}@({x[j]:.2f},{z[j]:.2f})'
        gap = g.STOP_TRAVEL + g.ARM_THICK-thickness + u[stop,1].min()
        print(delta,'N',f.round(4),'bend',(C@f).round(4),'gap',round(gap,3),
              'P1',peak(tensile),'VM',peak(vm),'strain%',peak(100*eps))

    # Frictionless rigid PCB and stop planes. Add violated unilateral
    # constraints and release tensile contacts, reusing the same factor.
    crown = p[:,1] > cap + .12
    sign = np.where(crown,-1.,1.)
    cache = {}
    for travel, high in ((.7,0.),(1.3,0.),(1.3,.3)):
        space = g.STOP_TRAVEL + g.ARM_THICK - thickness - high
        target = np.where(crown,travel+p[:,1]-cap-r,-space)
        active = []
        disp = np.zeros(p.size)
        for _ in range(200):
            violation = np.where(crown|stop,target-sign*disp[1::2],-np.inf)
            if violation.max()<1.e-9:
                break
            j = int(violation.argmax())
            active.append(j)
            if j not in cache:
                rhs = np.zeros(p.size)
                rhs[2*j+1] = sign[j]
                field = np.zeros_like(rhs)
                field[free] = lu.solve(rhs[free])
                cache[j] = field
            while active:
                basis = np.column_stack([cache[j] for j in active])
                compliance = sign[active,None]*basis[2*np.array(active)+1]
                forces = np.linalg.solve(compliance,target[active])
                if forces.min()>=0:
                    disp = basis@forces
                    break
                active.pop(forces.argmin())
        else:
            raise RuntimeError("contact did not converge")
        stresses = np.array([(D@strain(L)@disp[dof][...,None]).squeeze(-1) for L in samples])
        sx,sz,tau = stresses.transpose(2,0,1)
        m = .5*(sx+sz)
        d = np.hypot(.5*(sx-sz),tau)
        vm = np.sqrt(m*m+3*d*d)
        s1 = m+d
        u = disp.reshape(-1,2)
        print('contact',travel,high,'PCB/stop N per arm',
              round(forces[crown[active]].sum()/2,4),round(forces[stop[active]].sum()/2,4),
              'gap',round(space+u[stop,1].min(),4),'P1',peak(s1),'VM',peak(vm))
        if h==.08 and thickness==1.30 and not high:
            np.savez(f'/tmp/a5stress{travel}.npz',p=p,t=t,u=u,vm=vm,s1=s1)

if __name__=='__main__':
    for h in (.16,.08,.04):
        solve(h)
    for thickness in (1.,1.6):
        solve(.08,thickness)
