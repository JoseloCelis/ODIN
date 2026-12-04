function [ x,y,r ] = Circulo_MC( puntosOri )
%def Circulo_MC(puntosOri):
%Circulo de minimos cuadrados con GaussNewton, manda llamar a Circulo linearizado  y leugo  itera GaussNewton
    [nr nc] = size(puntosOri);
    %nr,nc=puntosOri.shape
    %%puntos0=zeros(nr,nc)
    %puntos0=np.zeros((nr,nc))
    puntos0=puntosOri;
    %puntos0=np.copy(puntosOri)
    Xt=sum(puntosOri(:,1))/nr;
    Yt=sum(puntosOri(:,2))/nr;
    puntos0(:,1)=puntosOri(:,1)-Xt;
    puntos0(:,2)=puntosOri(:,2)-Yt;
    [x,y,r]=Circulo_simple(puntos0); 
    d=zeros(nr,1);
    J=zeros(nr,3);
    px=32;
    py=.2;
    pr=.3;
    while (sqrt(px^2+py^2+pr^2)>1e-12)%1e-12
        %minimo=sqrt(px^2+py^2+pr^2);
        J(:,1)=-(puntos0(:,1)-x)/r;
        J(:,2)=-(puntos0(:,2)-y)/r;
        J(:,3)=-1;
        for i=1:nr
            d(i)=sqrt((puntos0(i,1)-x)^2+(puntos0(i,2)-y)^2)-r;
        end
        C1=J'*J;
        C2=J'*-d;
        sol=C1\C2;
        %sol = linsolve(J,-d) 
        %px,py,pr = np.linalg.lstsq(J, -d,rcond=None)[0]
        px=sol(1);
        py=sol(2);
        pr=sol(3);
        x=x+px;
        y=y+py;
        r=r+pr;
    end   
    x=x+Xt;
    y=y+Yt;
    %return x,y,r
end

