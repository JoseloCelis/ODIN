function [ x, y, r, pv ] = Circulo_simple( puntos0 )
%def Circulo_simple(puntos0):
    
    [nr nc] = size(puntos0);
    %nr,nc=puntos0.shape
    %A=np.zeros((nr,3))
    %y=zeros(nr,1);
    %y=np.zeros((nr,1))
    A(:,1)=2*puntos0(:,1);
    A(:,2)=2*puntos0(:,2);
    A(:,3)=-1;
    %A[:,0]=2*puntos0[:,0]
    %A[:,1]=2*puntos0[:,1]
    %A[:,2]=-1
           
    y=puntos0(:,1).^2+puntos0(:,2).^2;
    %y=puntos0[:,0]**2+puntos0[:,1]**2
    C1=A'*A;
    C2=A'*y;
    sol=C1\C2;
    C=A\y;
    %sol = linsolve(A,y);
    %x,y,s = np.linalg.lstsq(A, y,rcond=None)[0]
    %r=math.sqrt(x**2+y**2-s)
    x=sol(1);
    y=sol(2);
    s=sol(3);
    r=sqrt(x^2+y^2-s);
    for i=1:nr
        res(i)=abs(sqrt((puntos0(i,1)-x)^2+(puntos0(i,2)-y)^2)-r);
    end
    pv=max(res)-min(res);
  %return x,y,r


end

