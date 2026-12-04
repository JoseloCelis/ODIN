function [puntos0] = findCircle(puntos, re, xd, yd, dibuja)

if nargin < 2
    dibuja = 0; 
    re = 0;
end

if nargin == 2
    dibuja = re; 
    re = 0;
end

if nargin == 4 
    dibuja = 0;
end

% if nargin < 4 
%     error('FINDLINES:: Se debe especificar los parametros aproximados del circulo');
% end

[nr, nc]=size(puntos);
% if (nc > 2)
%     ImClear=Imbinary;
%     [row,col]=find(Imbinary>0);
%     puntos0=[row col];
% else
%    puntos0=Imbinary;
%    col = puntos(:,1);
%    row = puntos(:,2);
    %puntos=[row, col];
%end

if (re>0)
j=1;
%---------Busca circulos concentricos    
%---------Busca bordes de circulo de acuerdo a parametros estimado por el usuario
    for i=1:nr
        %sqrt((puntos(i,1)-xd)^2 + (puntos(i,2)-yd)^2)
        if (sqrt((puntos(i,1)-xd)^2 + (puntos(i,2)-yd)^2)>=re-10 && sqrt((puntos(i,1)-xd)^2 + (puntos(i,2)-yd)^2)<=re+10)
            puntos0(j,1)=puntos(i,1);
            puntos0(j,2)=puntos(i,2);
            j=j+1;
        end
    end    
%     for i=1:nc
%         for j = 1:nr
%             if (sqrt((i-xd)^2 + (j-yd)^2)<=re-5 || sqrt((i-xd)^2 + (j-yd)^2)>=re+5)
%                 ImClear(j,i)=0;
%             end
%         end    
%     end
%    [row,col]=find(ImClear>0);
    %[row,col]=find(puntos0>0);
    %puntos0=[col,row];
%    imshow(ImClear,[]);
else
    puntos0=puntos;
    [puntos, k] = sort(puntos0(:,1));
    puntos = [puntos puntos0(k,2)];
    x = puntos(:,1).';
    y = puntos(:,2).';
    %puntos=[row, col];
    
    %x = puntos(:,2).';
    %y = puntos(:,1).';
 
    l=[1 diff(x)];
    l(l<6)=1;
    k=[1 find(l>6)];
    h=diff(k);
    o=max(h);
      
    k=[k length(x)+1];
    for j=1:length(k)-1
        v=sum(l(k(j)+1:k(j+1)-1))+1;
        if v == max(diff(k))
           l(1:length(x))= 0;
           l(k(j):k(j+1)-1)=1;
           break;
        end
    end
    puntosX=x.*l;
    puntosY=y.*l;
    puntosX(puntosX==0)=[];
    puntosY(puntosY==0)=[];
    puntos=[puntosY; puntosX];
    puntos0=puntos.';
    [puntos,k] = sort(puntos0(:,1));
    puntos = [puntos puntos0(k,2) ];
    
    x = puntos(:,2).';
    y = puntos(:,1).';
    l=[1 diff(y)];
    l(l<=6)=1;
    k=[1 find(l>6)];
    h=diff(k);
    o=max(h);
    k=[k length(y)+1];
    for j=1:length(k)-1
        v=sum(l(k(j)+1:k(j+1)-1))+1;
        if v == max(diff(k))
           l(1:length(y))= 0;
           l(k(j):k(j+1)-1)=1;
           break;
        end
    end
    puntosY=y.*l;
    puntosX=x.*l;
    puntosY(puntosY==0)=[];
    puntosX(puntosX==0)=[];
    puntos=[puntosY; puntosX];
    puntos=puntos.';
    [puntos0,k] = sort(puntos(:,2));
    puntos0 = [puntos0 puntos(k,1)]; 
end
if dibuja
    hold on;
    plot(puntos0(:,1),puntos0(:,2),'y.','LineWidth',1,'MarkerSize',1); 
end
% 0º
% x1=R*cos(2*pi);
% y1=R*cos(2*pi);
% for i=x1-100:x1+100
%     for j = y1-100:y1+100
%         matrix(j,i) = 1;
%     end
% end
% imshow(matrix,[]); 
% pause
% 90º
% x1=R*cos(pi/2);
% y1=R*cos(pi/2);
% for i=x1-5:x1+5
%     for j = y1-5:y1+5
%         matrix(j,i) = 0;
%     end
% end
% 
% 180º
% x1=R*cos(pi);
% y1=R*cos(pi);
% for i=x1-5:x1+5
%     for j = y1-5:y1+5
%         matrix(j,i) = 0;
%     end
% end
% 
% 270
% x1=R*cos(3*pi/2);
% y1=R*cos(3*pi/2);
% for i=x1-5:x1+5
%     for j = y1-5:y1+5
%         matrix(j,i) = 0;
%     end
% end

end








