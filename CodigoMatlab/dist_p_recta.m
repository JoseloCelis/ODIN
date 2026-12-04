function [ res ] = dist_p_recta( x,y,param )
%def dist_p_recta(x,y,param):
%   Los parametros de la linea son punto x,y y cosenos directores

    res=sqrt(abs((x-param(1,1))^2+(y-param(1,2))^2-((param(1,3)*(x-param(1,1))+param(1,4)*(y-param(1,2)))^2)));

end

