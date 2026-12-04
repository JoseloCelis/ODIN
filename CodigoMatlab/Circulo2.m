function [ X,Y,r,puntos2,pv] = Circulo2( puntos0,puntos1 )
%def Circulo2(puntos0,puntos1):
%Circulo Robusto… Recibe puntos filtrados, aquellos que pertenecen al circulo o están cercanos, y además los puntos totales, los bordes completos, manda llamar a ciruclo GaussNewton

    [nr nc] = size(puntos1);
    %nr,nc=puntos1.shape
    %%puntos2=zeros(nr,nc);
    %puntos2=np.zeros((nr,nc))
    npts=nr;
    valido=ones(nr,1);
    %valido=np.ones((nr,1))
    res=zeros(nr,1);
    %res=np.zeros((nr,1))
    %%puntos=zeros(nr,2);
    %puntos=np.zeros((nr,2))
    banda=65;
    step=0.1;
    k=1;
    %puntos0=puntos0+1;
    %puntos1=puntos1+1;
    first=1;
    %l=0;
    nrf=nr;
    while ((nrf>npts*.2) && (banda>0.3))
        if (first==1)
            [X,Y,r]=Circulo_MC(puntos0);
        else
            [X,Y,r]=Circulo_MC(puntos2);%puntos2(1:k,:));
            k=1;
            clearvars puntos2;
            %puntos2=zeros(k,k);
        end
        j=1;
        %k=1;
        
        %puntos2=puntos2*0.0;
        for i=1:nr
            if (valido(i)==1)
                res(j)=abs(sqrt((puntos1(i,1)-X)^2+(puntos1(i,2)-Y)^2)-r);
                if (res(j)>banda)
                    valido(i)=0;
                    npts=npts-1;
                else
                    puntos2(k,:)=puntos1(i,:);
                    k=k+1;
                end
                j=j+1;
            end
        end
        if (first==1)
            first=0;
        end
        nrf=npts;
        banda=banda-step;
        pv=max(res)-min(res);
        clearvars res;
        %l=l+1;
    end
    %return X,Y,r,puntos2
end

