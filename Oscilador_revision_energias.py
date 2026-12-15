# 1. FUNCIONES DE LA SIMULACIÓN
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from functools import reduce
from math import gcd
from matplotlib.animation import FuncAnimation
from IPython.display import display, HTML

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


def mostrar_evolucion(x,tiempos,modelos,comparar,repetir,T):
    fig,axes=plt.subplots(4 if comparar else 3,2,figsize=(10.2,8.7 if comparar else 7),dpi=65)
    fig.suptitle('Evolución temporal — H frente a H₀' if comparar else 'Evolución temporal — H₀')
    ax_rho,ax_psi,*ejes=axes.flat
    ref=modelos['H0']; datos=modelos['H'] if comparar else ref
    color='#187768'; color0='#64748b'
    ax_rho.plot(x,ref['rho'][0],':',color='#999999',lw=1,label='t=0')
    lr,=ax_rho.plot(x,datos['rho'][0],color=color,label='H' if comparar else 'H₀')
    ax_rho.set(title='Densidad de probabilidad',xlabel='Posición x',ylabel=r'$|\Psi(x,t)|^2$',ylim=(0,1.15*max(v['rho'].max() for v in modelos.values())))
    texto=ax_rho.text(.02,.95,'',transform=ax_rho.transAxes,va='top',fontsize=8)
    real,=ax_psi.plot(x,datos['psi'][0].real,color='#2269a1',label='Real · H' if comparar else 'Real')
    imag,=ax_psi.plot(x,datos['psi'][0].imag,color='#a04365',label='Imaginaria · H' if comparar else 'Imaginaria')
    if comparar:
        lr0,=ax_rho.plot(x,ref['rho'][0],'--',color=color0,label='H₀')
        real0,=ax_psi.plot(x,ref['psi'][0].real,'--',color='#2269a1',alpha=.7,label='Real · H₀')
        imag0,=ax_psi.plot(x,ref['psi'][0].imag,'--',color='#a04365',alpha=.7,label='Imaginaria · H₀')
    amp=1.15*max(abs(v['psi']).max() for v in modelos.values())
    ax_psi.set(title='Función de onda compleja',xlabel='Posición x',ylabel=r'$\Psi(x,t)$',ylim=(-amp,amp))
    ax_rho.legend(fontsize=7,loc='upper right'); ax_psi.legend(fontsize=7,ncol=2 if comparar else 1,loc='upper right')
    nombres=['posicion','dx','dp','producto']
    titulos=['Posición promedio','Incertidumbre en posición','Incertidumbre en momento','Producto de incertidumbres']
    etiquetas=[r'$\langle x\rangle$',r'$\Delta x$',r'$\Delta p$',r'$\Delta x\Delta p$']
    cursores=[]
    def curva(ax,y,titulo,etiqueta,y0=None,energia=False):
        ax.plot(tiempos,y,color=color,lw=1.7,label='⟨H₁⟩' if energia else ('H' if comparar else 'H₀'))
        if y0 is not None:
            ax.plot(tiempos,y0,'--',color=color0,lw=1.3,label='H₀')
        ymin=min(y.min(),y0.min()) if y0 is not None else y.min()
        ymax=max(y.max(),y0.max()) if y0 is not None else y.max()
        if energia:
            ymin=min(ymin,0); ymax=max(ymax,0)
            ax.axhline(0,color='#777777',lw=.8,ls=':')
        margen=max(.12*(ymax-ymin),.04*max(abs(ymin),abs(ymax)),.0001 if energia else .02)
        for k in range(1,round(tiempos[-1]/T)+1):
            ax.axvline(k*T,color='#cbd5e1',lw=.7)
        punto,=ax.plot([0],[y[0]],'o',color='#a04365',ms=4)
        vertical=ax.axvline(0,color='#a04365',alpha=.5,lw=.9)
        cursores.append((punto,vertical,y))
        ax.set(title=titulo,xlabel='Tiempo físico t',ylabel=etiqueta,xlim=(0,tiempos[-1]),ylim=(ymin-margen,ymax+margen))
        ax.grid(alpha=.2); ax.legend(fontsize=7,loc='upper right')
    for ax,n,titulo,etiqueta in zip(ejes,nombres,titulos,etiquetas):
        curva(ax,datos['obs'][n],titulo,etiqueta,ref['obs'][n] if comparar else None)
    prod=ejes[3]; prod.axhline(hbar/2,color='#444444',ls=':',label=r'Límite $\hbar/2$')
    if prod.get_ylim()[0]>hbar/2:
        prod.set_ylim(hbar/2-.06,prod.get_ylim()[1])
    prod.legend(fontsize=7,loc='upper right')
    if comparar:
        # NUEVO: solo el gráfico solicitado por el profesor, sin agregar otros de energía.
        curva(ejes[4],datos['energias']['H1'],'Energía promedio de la perturbación',r'$\langle H_1(t)\rangle$',energia=True)
        ejes[5].axis('off')
        ejes[5].text(.04,.8,'Energía total conservada\n'+r'$\langle H\rangle=\langle H_0\rangle+\langle H_1\rangle$'+'\n\n'+f"⟨H⟩(0) = {datos['energias']['H'][0]:.6g}\n"+f"⟨H⟩(final) = {datos['energias']['H'][-1]:.6g}",va='top',fontsize=10)
    def actualizar(i):
        t=tiempos[i]
        lr.set_ydata(datos['rho'][i]); real.set_ydata(datos['psi'][i].real); imag.set_ydata(datos['psi'][i].imag)
        if comparar:
            lr0.set_ydata(ref['rho'][i]); real0.set_ydata(ref['psi'][i].real); imag0.set_ydata(ref['psi'][i].imag)
        texto.set_text(f't={t:.5g} | t/T={t/T:.3f}')
        for punto,vertical,y in cursores:
            punto.set_data([t],[y[i]]); vertical.set_xdata([t,t])
        return []
    fig.tight_layout(rect=[0,0,1,.96])
    frames=np.unique(np.linspace(0,len(tiempos)-1,min(91,len(tiempos)),dtype=int))
    fps=(len(frames)-1)/DURACION_PANTALLA
    animacion=FuncAnimation(fig,actualizar,frames=frames,interval=1000/fps,repeat=repetir,blit=False)
    plt.close(fig)
    # Evitar que el límite predeterminado de Matplotlib trunque silenciosamente la animación.
    with plt.rc_context({'animation.embed_limit': 64.0}):
        display(HTML(animacion.to_jshtml(fps=fps,default_mode='loop' if repetir else 'once',embed_frames=True)))


def simular(omega,entradas,repetir=True,b=None,alpha=0.0,ciclos=1,mostrar=True):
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
        if error_base>1e-3: print(f'AVISO: sensibilidad a la base (diferencia máxima={error_base:.3g}).')
        if error_base>.05: print('ATENCIÓN: las curvas perturbadas no son estables ante la ampliación de la base; reduce α, b, n o los ciclos.')
        if b%2 and alpha>0: print('AVISO: potencial impar no acotado por abajo. Aproximación local en base finita.')
        if alpha>=.3: print('ADVERTENCIA: α≥0.3 puede estar fuera del régimen perturbativo.')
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
    if not mostrar: return salida
    display(HTML('<h3>Estado fundamental y densidad inicial</h3>'))
    fig,(ax0,ax1)=plt.subplots(1,2,figsize=(10,3.3),layout='constrained')
    ax0.plot(x,funcion_onda(0,x,omega)); ax0.set(xlim=(-4*longitud,4*longitud),title='Estado fundamental · H₀',xlabel='Posición x',ylabel=r'$\psi_0(x)$')
    ax0.text(.98,.93,f'E₀={hbar*omega/2:.4g}\nΔx={longitud/np.sqrt(2):.4g}\nΔp={hbar/(longitud*np.sqrt(2)):.4g}',transform=ax0.transAxes,ha='right',va='top')
    rho=modelos['H0']['rho'][0]; ax1.plot(x,rho); ax1.fill_between(x,rho,alpha=.13); ax1.set(title='Superposición inicial · t=0',xlabel='Posición x',ylabel=r'$|\Psi(x,0)|^2$')
    plt.show(); plt.close(fig)
    display(HTML('<h3>Estados ingresados (base armónica)</h3>'))
    display(pd.DataFrame({'Estado n':numeros,'Probabilidad (%)':100*p,'Fase (rad)':fases,'Energía armónica Eₙ⁽⁰⁾':hbar*omega*(np.array(numeros)+.5)}).round(6))
    resumen=[('Modo','H frente a H₀' if comparar else 'H₀'),('Frecuencia angular ω',omega),('Ciclos solicitados',ciclos),('Periodo armónico de referencia T',T),('Tiempo físico final',ciclos*T)]
    if comparar: resumen += [('Potencia b',b),('Intensidad α',alpha),('Coeficiente λ',lambda_val)]
    resumen += [('Energía promedio ⟨H₀⟩(0)',energ['H0'][0]),('Energía promedio ⟨H₁⟩(0)',energ['H1'][0]),('Energía promedio ⟨H⟩(0)',energ['H'][0]),('⟨x⟩(0)',obs['posicion'][0]),('⟨p⟩(0)',obs['momento'][0]),('Δx(0)',obs['dx'][0]),('Δp(0)',obs['dp'][0]),('Δx(0)·Δp(0)',obs['producto'][0]),('Límite ℏ/2',hbar/2),('Mínimo Δx·Δp (muestras)',obs['producto'].min()),('Máximo Δx·Δp (muestras)',obs['producto'].max()),('Integral inicial |Ψ|²',salida['norma'])]
    display(HTML('<h3>Resultados del oscilador</h3>')); display(pd.DataFrame(resumen,columns=['Magnitud','Valor']))
    if comparar:
        display(HTML('<h3>Energías evaluadas sobre el estado evolucionado con H</h3>')); display(tabla_energia.round(8))
        print(f'Referencia sin perturbación: ⟨H₀⟩ = {modelos["H0"]["energias"]["H0"][0]:.8g} (constante).')
        print(f'Desviación máxima de la energía total respecto a t=0: {error_energia:.3e}')
        print(f'Diferencia máxima al ampliar la base: {error_base:.3e}')
        if np.max(abs(d['norma_espacial']-1))>1e-3: print('AVISO: parte de la densidad puede estar fuera del intervalo espacial mostrado.')
    display(HTML('<h3>Recurrencias y fidelidad</h3>')); display(tabla_recurrencias_armonicas(activos,T,ciclos)); display(rec.round(7))
    if comparar: print('La tabla kT no presupone recurrencias exactas para H ni descarta retornos en otros instantes.')
    mostrar_evolucion(x,tiempos,modelos,comparar,repetir,T)
    return salida


# 2. INGRESO DE DATOS
from decimal import Decimal, InvalidOperation


def pedir_float(mensaje):
    while True:
        try:
            v=float(input(mensaje).strip().replace(',','.'))
            if np.isfinite(v): return v
        except ValueError: pass
        print('Ingrese un número válido.')


def pedir_entero(mensaje):
    while True:
        try: return int(input(mensaje))
        except ValueError: print('Ingrese un número entero.')


def pedir_probabilidad(restante):
    while True:
        try:
            p=Decimal(input(f'Probabilidad P (disponible {restante}): ').strip().replace(',','.'))
            if p.is_finite() and 0<=p<=restante: return p
        except InvalidOperation: pass
        print(f'Ingrese una probabilidad entre 0 y {restante}.')


def ingresar_datos():
    print('OSCILADOR ARMÓNICO CUÁNTICO\n1. Sin perturbación\n2. Con perturbación (comparar H y H₀)')
    while True:
        modo=pedir_entero('Seleccione 1 o 2: ')
        if modo in (1,2): break
    while True:
        omega=pedir_float('\nFrecuencia angular ω: ')
        if omega>0: break
        print('ω debe ser mayor que cero.')
    while True:
        cantidad=pedir_entero('\n¿Cuántos estados desea ingresar?: ')
        if cantidad>=1: break
        print('Ingrese al menos un estado.')
    entradas=[]; utilizados=set(); restante=Decimal('1')
    for i in range(cantidad):
        print(f'\nEstado {i+1}')
        while True:
            n=pedir_entero('Número cuántico n: ')
            if n>=0 and n not in utilizados: break
            print('n debe ser no negativo y no repetirse.')
        # NUEVO: solo se piden las primeras N-1 probabilidades.
        if i==cantidad-1:
            P=restante
            print(f'Probabilidad asignada automáticamente: {P} ({P*100}%).')
        else:
            P=pedir_probabilidad(restante)
        restante-=P
        if n==0:
            fase=0.0; print('Para n=0, fase φ₀=0.')
        else:
            fase=pedir_float('Fase en radianes: ')
        entradas.append({'n':n,'P':float(P),'fase':fase}); utilizados.add(n)
    print('\nLas probabilidades suman 100%.'); entradas.sort(key=lambda d:d['n'])
    b=None; alpha=0.0
    if modo==2:
        while True:
            b=pedir_entero('\nPotencia b de λx^b (3 a 15): ')
            if 3<=b<=15: break
            print('Ingrese una potencia entre 3 y 15.')
        while True:
            alpha=pedir_float('Intensidad α (0≤α<1): ')
            if 0<=alpha<1: break
            print('α debe estar entre 0 y 1, excluido 1.')
    while True:
        ciclos=pedir_entero('\n¿Cuántos ciclos desea representar? (1 a 12): ')
        if 1<=ciclos<=12: break
    while True:
        r=input('\n¿Desea repetir la animación? (s/n): ').strip().lower()
        if r in {'s','sí','si','n','no'}: break
    return dict(omega=omega,entradas=entradas,repetir=r in {'s','sí','si'},b=b,alpha=alpha,ciclos=ciclos)

resultado=simular(**ingresar_datos())
