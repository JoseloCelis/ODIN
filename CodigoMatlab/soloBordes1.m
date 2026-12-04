function [ puntos ] = soloBordes()
nimagenes=1;
nombre = strcat('C:\Users\jolopez\Documents\Proyecto IADB\Detector de Circulos\','new','.txt')
valores = load(nombre);

for i=1:nimagenes
    nombreI=strcat('C:\Users\jolopez\Desktop\presentacion brasil 2019 IADB 3\Reales\lineas\','INMETRO',num2str(i+23,'%02.0f'),'.bmp')
    highE=imread(nombreI);
    [nr, nc]=size(highE);
    %yTop=300;yBot=550;
    yTop=1;yBot=nr;
    l=1; 
    imshow(highE);
    for j=yTop:yTop+yBot-1
        x1(l)=valores(i,1)+(((j-valores(i,2))/valores(i,4))*valores(i,3));
        x2(l)=valores(i,6)+(((j-valores(i,7))/valores(i,9))*valores(i,8));
        %highE(j,x1(l))=0;
        l=l+1;
    end

   line(x1,(yTop:yTop+nr-1),'Color','r');
   line(x2,(yTop:yTop+nr-1),'Color','r');
   
   fig=get(0,'CurrentFigure'); 
   k = strfind(nombreI,'.');
   ultimo=max(k);
   token = nombreI(1:ultimo);
   %saveas(fig,strcat(token, 'ajuste.bmp'))
   delete(fig);
end

end

