# 1. FUNCIONES DE LA SIMULACIÓN
import numpy as np
import pandas as pd
from functools import reduce
from math import gcd

m = 1.0
hbar = 1.0
DURACION_PANTALLA = 12.0


def funcion_onda(n, x, omega):
    k = m*omega/hbar
    anterior = (k/np.pi)**0.25*np.exp(-k*x*x/2)
    if n == 0:
        return anterior
    actual = np.sqrt(2*k)*x*anterior
    for j in range(1,n):
        anterior, actual = actual, np.sqrt(2*k/(j+1))*x*actual - np.sqrt(j/(j+1))*anterior
    return actual


def tabla_recurrencias_armonicas(activos, T, ciclos):
    g = reduce(gcd, (n-min(activos) for n in activos), 0)
    q = reduce(gcd, (2*n+1 for n in activos))
    def instantes(paso):
        if paso is None:
            return 'Todos los instantes'
        cantidad = int(np.floor(ciclos*T/paso+1e-9))
        if not cantidad:
            return 'Ninguno en el intervalo'
        if cantidad > 8:
            return f'k × {paso:.6g}, k=1,…,{cantidad}'
        return ', '.join(f'{k*paso:.6g}' for k in range(1,cantidad+1))
    pasos = [T/g if g else None, 2*T/q]
    return pd.DataFrame({'Tipo':['Mismo estado físico (hasta fase global)','Misma función de onda compleja'],
                         'Intervalo':['Continuo' if p is None else f'{p:.6g}' for p in pasos],
                         'Instantes':[instantes(p) for p in pasos]})


def evolucion_h0(inicial, tiempos, omega):
    return inicial[None,:]*np.exp(-1j*omega*tiempos[:,None]*(np.arange(inicial.size)+.5))


def operadores_energia(dim, omega, b, alpha):
    """H0 y H1 en unidades de energía (no divididos por omega)."""
    H0 = hbar*omega*np.diag(np.arange(dim)+.5)
    if b is None or alpha == 0:
        return H0, np.zeros_like(H0)
    # Q=sqrt(omega)*x, pues m=hbar=1. Ampliar antes de elevar evita
    # perder contribuciones de niveles intermedios fuera de la subbase.
    ext = dim+b+2
    a = np.diag(np.sqrt(np.arange(1,ext)/2),1)
    Q = a+a.T
    H1 = hbar*omega*alpha*np.linalg.matrix_power(Q,b)[:dim,:dim]
    return H0, H1


def evolucion_h(inicial, tiempos, omega, b, alpha):
    H0, H1 = operadores_energia(inicial.size,omega,b,alpha)
    H = H0+H1
    if alpha == 0:
        return evolucion_h0(inicial,tiempos,omega), H0, H1
    E,V = np.linalg.eigh(H)
    c = V.conj().T@inicial
    estados = (np.exp(-1j*tiempos[:,None]*E[None,:]/hbar)*c[None,:])@V.T
    estados[0] = inicial
    return estados,H0,H1


def promedio(estados,A):
    return np.sum(estados.conj()*(estados@A.T),axis=1).real


def energias_temporales(estados,H0,H1):
    # NUEVO: los tres operadores evaluados sobre el MISMO estado evolucionado con H.
    return {'H0':promedio(estados,H0),'H1':promedio(estados,H1),
            'H':promedio(estados,H0+H1)}


def observables(estados,omega):
    dim=estados.shape[1]
    a=np.diag(np.sqrt(np.arange(1,dim+1)),1)
    X=np.sqrt(hbar/(2*m*omega))*(a+a.T)
    P=1j*np.sqrt(m*hbar*omega/2)*(a.T-a)
    extra=np.pad(estados,((0,0),(0,1)))
    def momentos(A):
        aplicado=extra@A.T
        media=np.sum(extra.conj()*aplicado,axis=1).real
        segundo=np.sum(abs(aplicado)**2,axis=1)
        return media,np.sqrt(np.maximum(segundo-media**2,0))
    posicion,dx=momentos(X)
    momento,dp=momentos(P)
    return dict(posicion=posicion,momento=momento,dx=dx,dp=dp,producto=dx*dp)


def fidelidad(estados,inicial):
    return np.clip(abs(estados@inicial.conj())**2,0,1)


def simular(omega,entradas,repetir=True,b=None,alpha=0.0,ciclos=1,avisos=None):
    if avisos is None: avisos=[]
    numeros=[d['n'] for d in entradas]
    p=np.array([d['P'] for d in entradas],float); fases=np.array([d['fase'] for d in entradas],float)
    if (not np.isfinite(omega) or omega<=0 or not numeros or any(not isinstance(n,(int,np.integer)) or n<0 for n in numeros) or len(set(numeros))!=len(numeros) or not np.isfinite(p).all() or not np.isfinite(fases).all() or np.any((p<0)|(p>1)) or not np.isclose(p.sum(),1,rtol=0,atol=1e-9)):
        raise ValueError('Datos iniciales inválidos.')
    if not isinstance(ciclos,(int,np.integer)) or not 1<=ciclos<=12:
        raise ValueError('Ciclos entre 1 y 12.')
    comparar=b is not None
    if comparar and (not isinstance(b,(int,np.integer)) or not 3<=b<=15 or not np.isfinite(alpha) or not 0<=alpha<1):
        raise ValueError('b entero entre 3 y 15; 0≤α<1.')
    activos=[n for n,prob in zip(numeros,p) if prob>0]
    nmax=max(activos); dim=nmax+(max(24,2*b+8) if comparar else 2)
    if dim>120:
        raise ValueError('Caso demasiado grande para la base docente. Reduce n o b.')
    coef=np.sqrt(p)*np.exp(1j*fases); coef/=np.linalg.norm(coef)
    inicial=np.zeros(dim,complex)
    for n,c,prob in zip(numeros,coef,p):
        if prob>0: inicial[n]=c
    T=2*np.pi/omega; muestras=min(120,max(30,360//ciclos)); tiempos=np.linspace(0,ciclos*T,ciclos*muestras+1)
    estados0=evolucion_h0(inicial,tiempos,omega)
    H0,_=operadores_energia(dim,omega,None,0)
    modelos={'H0':{'estados':estados0,'energias':energias_temporales(estados0,H0,np.zeros_like(H0))}}
    error_base=None; lambda_val=0.0
    if comparar:
        estadosH,H0,H1=evolucion_h(inicial,tiempos,omega,b,alpha)
        modelos['H']={'estados':estadosH,'energias':energias_temporales(estadosH,H0,H1)}
        mayor=np.pad(inicial,(0,max(8,b))); estados_mayor,_,_=evolucion_h(mayor,tiempos,omega,b,alpha)
        error_base=np.linalg.norm(estados_mayor-np.pad(estadosH,((0,0),(0,mayor.size-dim))),axis=1).max()
        lambda_val=alpha*omega**(1+b/2)
        if error_base>1e-3: avisos.append(f'AVISO: sensibilidad a la base (diferencia máxima={error_base:.3g}).')
        if error_base>.05: avisos.append('ATENCIÓN: las curvas perturbadas no son estables ante la ampliación de la base; reduce α, b, n o los ciclos.')
        if b%2 and alpha>0: avisos.append('AVISO: potencial impar no acotado por abajo. Aproximación local en base finita.')
        if alpha>=.3: avisos.append('ADVERTENCIA: α≥0.3 puede estar fuera del régimen perturbativo.')
    longitud=np.sqrt(hbar/(m*omega)); xmax=longitud*(np.sqrt(2*nmax+1)+6)
    x=np.linspace(-xmax,xmax,900); base=np.array([funcion_onda(n,x,omega) for n in range(dim)])
    integrar=np.trapezoid if hasattr(np,'trapezoid') else np.trapz
    for modelo in modelos.values():
        estados=modelo['estados']; modelo['obs']=observables(estados,omega); modelo['psi']=estados@base
        modelo['rho']=abs(modelo['psi'])**2; modelo['fidelidad']=fidelidad(estados,inicial)
        modelo['norma_espacial']=integrar(modelo['rho'],x,axis=1)
    indices=np.arange(0,len(tiempos),muestras)
    rec=pd.DataFrame({'Ciclo k':np.arange(ciclos+1),'Tiempo kT':tiempos[indices],'F(kT) sin perturbación':modelos['H0']['fidelidad'][indices]})
    if comparar: rec['F(kT) con perturbación']=modelos['H']['fidelidad'][indices]
    d=modelos['H'] if comparar else modelos['H0']; energ=d['energias']; obs=d['obs']
    error_energia=float(np.max(abs(energ['H']-energ['H'][0])))
    tabla_energia=pd.DataFrame({'Magnitud':['⟨H₀⟩','⟨H₁⟩','⟨H⟩'], 't=0':[energ[k][0] for k in ['H0','H1','H']], 't final':[energ[k][-1] for k in ['H0','H1','H']], 'Mínimo':[energ[k].min() for k in ['H0','H1','H']], 'Máximo':[energ[k].max() for k in ['H0','H1','H']]})
    salida=dict(T=T,tiempos=tiempos,x=x,modelos=modelos,fidelidades=rec,tabla_energia=tabla_energia,lambda_val=lambda_val,error_base=error_base,error_energia=error_energia,norma=modelos['H0']['norma_espacial'][0])
    if comparar and np.max(abs(d['norma_espacial']-1))>1e-3:
        avisos.append('Parte de la densidad puede estar fuera del intervalo espacial mostrado.')
    salida.update(avisos=avisos, recurrencias=tabla_recurrencias_armonicas(activos,T,ciclos),
                  fundamental=base[0], rango=4*longitud, limite=hbar/2,
                  anotacion=[hbar*omega/2,longitud/np.sqrt(2),hbar/(longitud*np.sqrt(2))],
                  niveles=hbar*omega*(np.array(numeros)+.5), porcentajes=100*p,
                  cuadros=np.unique(np.linspace(0,len(tiempos)-1,min(91,len(tiempos)),dtype=int)),
                  duracion=DURACION_PANTALLA, razon=tiempos/T)
    return salida
