function [ parametros ] = EucSpace(valores, numlineas )
%UNTITLED4 Summary of this function goes here
%   Detailed explanation goes here
    parametros=zeros(1,4);
    for k=1:numlineas
        if (valores(k,2)<0)
            parametros(1,3)=cos(pi/2+valores(k,2));
        else
            parametros(1,3)=cos(pi/2-valores(k,2));
        end
        parametros(1,4)=1-parametros(1,3)^2;

        parametros(1,1)=valores(k,1)*cos(valores(k,2));
        parametros(1,2)=valores(k,1)*sin(valores(k,2));
    end
end

