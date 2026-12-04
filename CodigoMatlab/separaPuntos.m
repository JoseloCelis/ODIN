function [Izq,Der,arriba,abajo,sobrante] = separaPuntos(Gx, Gy, puntos, threshold, color, dibuja)
%UNTITLED Summary of this function goes here
%   Detailed explanation goes here
if nargin < 4
    color=0;
end

Izq=[];Der=[];arriba=[];abajo=[];sobrante=[];sobranteGX=[];sobranteGY=[];

Gx=Gx/(max(Gx(:)));
Gy=Gy/(max(Gy(:)));
uthresh=threshold;
lthresh=threshold*threshold;

i=1;d=1;w=1;
for n=1:numel(puntos(:,1))
    if (color)
        %Gx(puntos(n,2),puntos(n,1))
        if (Gx(puntos(n,2),puntos(n,1)) > 0)
            if (Gx(puntos(n,2),puntos(n,1)) >= threshold)
                Izq(i,:)=[puntos(n,1) puntos(n,2)];
                i=i+1;
            else
                sobranteGX(w,:)=[puntos(n,1) puntos(n,2)];
                w=w+1;       
            end
        else        
            if (Gx(puntos(n,2),puntos(n,1)) <= -threshold)
                Der(d,:)=[puntos(n,1) puntos(n,2)];
                d=d+1;        
            else
                sobranteGX(w,:)=[puntos(n,1) puntos(n,2)];
                w=w+1;
            end
        end
    else
        %Gx(puntos(n,2),puntos(n,1))
        if (Gx(puntos(n,2),puntos(n,1)) < 0)
            if (Gx(puntos(n,2),puntos(n,1)) <= -threshold)
                Izq(i,:)=[puntos(n,1) puntos(n,2)];
                i=i+1;
            else
                sobranteGX(w,:)=[puntos(n,1) puntos(n,2)];
                w=w+1;       
            end
        else        
            if (Gx(puntos(n,2),puntos(n,1)) >= threshold)
                Der(d,:)=[puntos(n,1) puntos(n,2)];
                d=d+1;        
            else
                sobranteGX(w,:)=[puntos(n,1) puntos(n,2)];
                w=w+1;
            end
        end
    end
end
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%% Pruebas
% if (numel(sobranteGX))
%     u=1;low=1;w=1;
%     for n=1:numel(sobranteGX(:,1))
%         if (Gy(sobranteGX(n,2),sobranteGX(n,1)) >= threshold)
%             arriba(u,:)=[sobranteGX(n,1) sobranteGX(n,2)];
%             u=u+1;       
%         elseif (Gy(sobranteGX(n,2),sobranteGX(n,1)) <= -threshold)
%             abajo(low,:)=[sobranteGX(n,1) sobranteGX(n,2)];
%             low=low+1;
%         else
%             sobrante(w,:)=[sobranteGX(n,1) sobranteGX(n,2)];
%             w=w+1;
%         end    
%     end
% end
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
if (numel(sobranteGX))
    u=1;low=1;w=1;
    for n=1:numel(puntos(:,1))
    if (color)
        %Gy(puntos(n,2),puntos(n,1))
        if (Gy(puntos(n,2),puntos(n,1)) > 0)
            if (Gy(puntos(n,2),puntos(n,1)) >= threshold)
                arriba(u,:)=[puntos(n,1) puntos(n,2)];
                u=u+1;
            else
                sobranteGY(w,:)=[puntos(n,1) puntos(n,2)];
                w=w+1;       
            end
        else        
            if (Gy(puntos(n,2),puntos(n,1)) <= -threshold)
                abajo(low,:)=[puntos(n,1) puntos(n,2)];
                low=low+1;        
            else
                sobranteGY(w,:)=[puntos(n,1) puntos(n,2)];
                w=w+1;
            end
        end
    else
        %Gy(puntos(n,2),puntos(n,1))
        if (Gy(puntos(n,2),puntos(n,1)) < 0)
            if (Gy(puntos(n,2),puntos(n,1)) <= -threshold)
                arriba(u,:)=[puntos(n,1) puntos(n,2)];
                u=u+1;
            else
                sobranteGY(w,:)=[puntos(n,1) puntos(n,2)];
                w=w+1;       
            end
        else        
            if (Gy(puntos(n,2),puntos(n,1)) >= threshold)
                abajo(low,:)=[puntos(n,1) puntos(n,2)];
                low=low+1;        
            else
                sobranteGY(w,:)=[puntos(n,1) puntos(n,2)];
                w=w+1;
            end
        end
    end
end
end
end

