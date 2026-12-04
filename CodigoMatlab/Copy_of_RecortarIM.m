function [ R, Izq, Top, xc, yc ] = RecortarIM( imagen, y, w, h, nombre)
imshow(imagen)
[xc,yc]=ginput(1);
Izq=round(xc)-((w/2)+1);

R=imagen(y:(y+h)-1,Izq:(Izq+w)-1);
Izq=Izq-1;Top=y-1;
k = strfind(nombre,'\');
ultimo=max(k);
token = nombre(1:ultimo);
imwrite(R,strcat(token, 'recorte.bmp'));
R=imagen(yc-w:yc+w,xc-w:xc+w);
%yc=(y2-y1)/2;
end
