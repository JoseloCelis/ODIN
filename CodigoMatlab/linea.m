function [ m, b, r, puntosf] = linea( puntos0, Imbinary)
%UNTITLED Summary of this function goes here
%   Detailed explanation goes here

if nargin < 2
    Imbinary = 0; % set threshold to default value
end

%if nargin == 2
%    error('FINDLINES:: Se debe especificar el centro aproximado del circulo');
%end

[nr nc]=size(puntos0);
%CMat=polyfit(puntos0(:,1),puntos0(:,2),1)
np=nr;
sX=0;
sY=0;
sXY=0;
sX2=0;
sY2=0;
j=0;

for i=1:np
    sX=sX+puntos0(i,1);
    sY=sY+puntos0(i,2);
    sX2=sX2+puntos0(i,1)^2;
    sY2=sY2+puntos0(i,2)^2;
    sXY=sXY+(puntos0(i,1)*puntos0(i,2));
    
    %j=j+1;
    %puntos(j,1)=puntos0(i,1);
    %puntos(j,2)=puntos0(i,2);
end
pX=sX/np;
pY=sY/np;

m=((np*sXY)-(sX*sY))/((np*sX2)-sX^2);
b=(sY/np)-(m*(sX/np));

A=[ones(size(puntos0(:,1))), puntos0(:,1)];
y=puntos0(:,2);

%C1=A'*A;
%C2=A'*y;
%C=C1\C2;
C=A\y;
r=sum((y-polyval(C,puntos0(:,1))).^2);


valido=ones(nr,1);
%banda=20*0.4;
banda=5;
step=.3;
while ((np>0.2*nr)&&(banda>1))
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
    
    %hold on;
    %plot(puntos(:,2),puntos(:,1),'r.','LineWidth',1,'MarkerSize',1);
    puntosf=puntos;
    %puntos(:,1)=puntos(:,1)-Xt;
    %puntos(:,2)=puntos(:,2)-Yt;
    
    Sx=sum(puntos(:,1));
    Sy=sum(puntos(:,2));
    Sxy=(puntos(:,1).')*(puntos(:,2));
    Sxx=(puntos(:,1).')*(puntos(:,1));
    Syy=(puntos(:,2).')*(puntos(:,2));    
       
     %opts.RECT = true; opts.TRANSA = true;
     %y2 = linsolve(A,b,opts)
     
    %np=Syy=termino independiente
    A=[np Sx;Sx Sxx];
    y=[Sy;Sxy];
    Sol = linsolve(A,y);
    b=Sol(1);
    m=Sol(2);
    
    %b1=Sol(1)+Yt;
    %m1=Sol(2)+Xt;
    j=1;
    for i=1:nr
        if (valido(i))
            res(j)=abs(puntos0(i,2)-(m*puntos0(i,1)+b));
            j=j+1;
            if (abs(puntos0(i,2)-(m*puntos0(i,1)+b))>banda)
                valido(i)=0;
                np=np-1;
            end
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

