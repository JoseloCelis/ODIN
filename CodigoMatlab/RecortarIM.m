function [ R, Izq, Top, h, w, xc, yc ] = RecortarIM( imagen, nombre, w, h, Top )

if nargin < 2
     error('RecortaImagen:: Se debe especificar la imagen y el directorio de ubicación');
end    

if nargin == 2
    rect = getrect();
    Izq=round(rect(1,1));
   % Izq=ceil(Izq);
    Top=round(rect(1,2));
    %Top=ceil(Top);
    w=round(rect(1,3));
    %w=ceil(w);
    h=round(rect(1,4));
    %h=ceil(h);
end

if nargin > 2 
    [xc,yc]=ginput(1);
    xc=round(xc);yc=round(yc);
end    
    
 if nargin==3 
     h=w-1;
 end

if nargin >= 3 && nargin < 5
    if h==0
        h=w-1;
    else
        h=h-1;
        w=w-1;
    end
    %Top=round((yc-(h/2))-1);
    %Izq=round((xc-(w/2))-1);
    Top=round(yc-(h/2));
    Izq=round(xc-(w/2));
end    

if nargin == 5
    if h==0
        h=w-1;
    else
        h=h-1;
        w=w-1;
    end
    if Top==0
        Top=round((yc-(h/2)));
    end
    Izq=round((xc-(w/2)));
end
   
R=imagen(Top:Top+h,Izq:Izq+w);

%figure; imshow(R);

% k = strfind(nombre,'\');
% ultimo=max(k);
% token = nombre(1:ultimo);
% imwrite(R,strcat(token, 'recorte.bmp'));
%[J, rect] = imcrop;

end
