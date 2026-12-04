function [resultados,r, finales] = Linea1(puntos, valores)
%UNTITLED4 Summary of this function goes here
%   Detailed explanation goes here
    for k=1:numel(valores(:,1))
        [ parametros ] = EucSpace(valores, numel(valores(:,1)));       
        [resultados(k,:),r(k),finales]=Linea_robusta(puntos,parametros);
        
    end
 end

