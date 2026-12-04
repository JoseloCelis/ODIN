function [ X, Y, r, puntosf] = Circulo(puntos0, Imbinary)
%UNTITLED Summary of this function goes here
%   Detailed explanation goes here
if nargin < 2
    Imbinary = 0; % set threshold to default value
end

%if nargin == 2
%    error('FINDLINES:: Se debe especificar el centro aproximado del circulo');
%end

[nr nc]=size(puntos0);
np=nr;
valido=ones(nr,1);
banda=13;
step=1;
while ((np>0.2*nr)&&(banda>=1))
    Xt=0;
    Yt=0;
    j=0;
    for i=1:nr
        if (valido(i))
            Xt=Xt+puntos0(i,1);
            Yt=Yt+puntos0(i,2);
            j=j+1;
            puntos(j,1)=puntos0(i,1);
            puntos(j,2)=puntos0(i,2);
        end
    end
    Xt=Xt/j;
    Yt=Yt/j;
    hold on;
    plot(puntos(:,1),puntos(:,2),'r.','LineWidth',1,'MarkerSize',1);
    pause;
    
    puntosf=puntos;
    puntos(:,1)=puntos(:,1)-Xt;
    puntos(:,2)=puntos(:,2)-Yt;
    
    Suu=(puntos(:,1).')*(puntos(:,1));
    Suv=(puntos(:,1).')*(puntos(:,2));
    Svv=(puntos(:,2).')*(puntos(:,2));
    Suuu=((puntos(:,1).').^2)*(puntos(:,1));
    Svvv=((puntos(:,2).').^2)*(puntos(:,2));
    Suvv=((puntos(:,2).').^2)*(puntos(:,1));
    Svuu=((puntos(:,1).').^2)*(puntos(:,2));

    A=[Suu Suv;Suv Svv];
    b=1/2*[Suuu+Suvv;Svvv+Svuu];
    Sol = linsolve(A,b);
    X=Sol(1);
    Y=Sol(2);
    r=sqrt(X^2+Y^2+(Suu+Svv)/np);
    X=Sol(1)+Xt;
    Y=Sol(2)+Yt;
    plot(X,Y,'y*','LineWidth',1,'MarkerSize',5);
    pause;
    j=1;
    for i=1:nr
        if (valido(i))
            res(j)=abs(sqrt((puntos0(i,1)-X)^2+(puntos0(i,2)-Y)^2)-r);
            dif(j)=abs(sqrt((puntos0(i,1)-X)^2+(puntos0(i,2)-Y)^2)-r);
            RMS=sqrt(sum(dif(1,:).*dif(1,:))/j);
            j=j+1;
            %if (RMS>1)
                 if (abs(r-sqrt((puntos0(i,1)-X)^2+(puntos0(i,2)-Y)^2))>banda)
                    valido(i)=0;
                    np=np-1;
                    %break;    
                 end
            %end    
        end
    end
    clearvars puntos
    clearvars res
    banda=banda-step;
    if nargin == 2
        imshow(Imbinary,[]);
    end
end
end

