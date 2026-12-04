function [lineas] = findLineas(Imbinary,numRow,thresh,ancho)

if nargin < 4
    ancho=15;
end

if nargin < 3
    thresh = 0.08; % set threshold to default value
end

if thresh < 0.08
    error('FINDLINES:: El valor del umbral debe ser mayor o igual a 0.08');
end

if nargin < 2
    error('FINDLINES:: Se debe especificar el numero de renglones de la imagen');
end

numCol = size(Imbinary,2); % number of columns in the binary image

if (numCol > 2)
    [yIndex xIndex] = find(Imbinary); % find x,y of edge pixels
    %numRow = size(Imbinary,1); % number of rows in the binary image
else
    puntos0=Imbinary;
    [puntos,k] = sort(puntos0(:,1));
    puntos0 = [puntos0(k,2) puntos];
    xIndex = puntos0(:,2);
    yIndex = puntos0(:,1);
end

hold on;
plot(round(xIndex),round(yIndex),'y+','LineWidth',1,'MarkerSize',1); 
i=1;
init=1;
for cnt=2:numel(yIndex)
   A=xIndex(init:cnt);
   desvstd(cnt-1) = std(A);
   if (std(A) > thresh && xIndex(cnt)-xIndex(cnt-1) >= ancho*0.20)%.25
       if ((cnt-init) > numRow * 0.14)%.25
        lineas{i} = ([yIndex(init:cnt-1) xIndex(init:cnt-1)]);
        i=i+1;init=cnt;
       else
        init=cnt;
       end
   end
end
if ((cnt-init) > numRow * 0.2)
    lineas{i} = ([yIndex(init:cnt) xIndex(init:cnt)]);
end
end
