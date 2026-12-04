function [ output_args ] = Escribe(geometria, ll, Imbinary, nombre, puntos)
%UNTITLED2 Summary of this function goes here
%   Detailed explanation goes here
hoja=strcat('hoja',num2str(ll,'%d'));
if nargin < 5
    [row,col]=find(Imbinary>0);
    puntos=[col,row];
    if geometria==0;
        if strcmpi(nombre,'')==0
            token = strtok(nombre,'.');
            file=fopen(strcat(token,'.txt'),'w');
            for cnt=1:numel(row) 
                fprintf(file,'%f\t %f\r\n',col(cnt), row(cnt));
            end
            fclose(file);
        else
            xlswrite('C:\Users\jolopez\Documents\Proyecto IADB\Imagenes Rodrigo\Circulos.xls',puntos,hoja,'A1');
        end
    else    
        if strcmpi(nombre,'')==0
            token = strtok(nombre,'.');
            file=fopen(strcat(token,'.txt'),'w');
            for cnt=1:numel(row) 
                fprintf(file,'%f\t %f\r\n',col(cnt), row(cnt));
            end
            fclose(file);
        else
            xlswrite('C:\Users\jolopez\Documents\Proyecto IADB\Imagenes Rodrigo\lineas.xls',puntos,hoja,'A1');
        end
    end    
else
    if geometria==0
        if strcmpi(nombre,'')==0
            token = strtok(nombre,'.');
            [nr nc] = size(puntos);    
            file=fopen(strcat(token,'.txt'),'w');
            for cnt=1:nr 
                fprintf(file,'%f\t %f\r\n',puntos(cnt,1), puntos(cnt,2));
            end
            fclose(file);
        else
            xlswrite('C:\Users\jolopez\Documents\Proyecto IADB\Imagenes Rodrigo\Circulos.xls',puntos,hoja,'A1');
        end
    else
        if strcmpi(nombre,'')==0
            token = strtok(nombre,'.');
            [nr nc] = size(puntos);    
            file=fopen(strcat(token,'.txt'),'w');
            for cnt=1:nr 
                fprintf(file,'%f\t %f\r\n',puntos(cnt,1), puntos(cnt,2));
            end
            fclose(file);
        else
            xlswrite('C:\Users\jolopez\Documents\Proyecto IADB\Imagenes Rodrigo\lineas.xls',puntos{1},hoja,'A1');
            xlswrite('C:\Users\jolopez\Documents\Proyecto IADB\Imagenes Rodrigo\lineas.xls',puntos{2},hoja,'C1');
        end
    end
end

