function [ output_args ] = TermRegular( input_args )
%UNTITLED7 Summary of this function goes here
%   Detailed explanation goes here
   nimagenes=1;varios=5;concentricos=0;
    %circulos=[1];
%    PLANTILLA DE COMPENSACION--------------------------------------------- 
    radio=148;%44,%148,17;
    %circulos =[2 4 5 6 8];
    circulos =[3 4 5 7 11];
    
    %MAX LEVY--------------------------------------------------------------
    %radioInt=500;ancho=89;
    %circulos =[1 2];
    
    for ll=1:nimagenes
highE = load(strcat('C:\Users\jolopez\Documents\Proyecto IADB\Detector de Circulos\bordes circulos\','Im',num2str(ll,'%04.0f'),'.txt'));
imshow(highE,[]);
pause;
[nr, nc]=size(highE);
if (varios==1)
            if (concentricos)
                [yDetected,xDetected,Accumulator] = houghcircle(highE,radioInt,200);
                for i=((ll*2)-1):(ll*2)-1
                    [x(i),y(i),r(i)] = FindPosCircle(highE,radioInt,xDetected(1),yDetected(1));c
                    [x(i+1),y(i+1),r(i+1)] = FindPosCircle(highE,round(r(i)+ancho),x(i),y(i));
                end
            else
                [row,col]=find(highE>0);
                %[y,x,r]=Circulo([row,col]);
                [y(ll),x(ll),r(ll)]=Circulo([row,col]);
            end
else


    [x0Detected,y0Detected,Accumulator] = transHough(highE,radio,40);
          hold on
          for i=1:numel(x0Detected)
           plot(x0Detected(i),y0Detected(i),'r+','LineWidth',1,'MarkerSize',10); 
           hold on
          end
          

          [yDetected,xDetected,Accumulator] = houghcircle(highE,radio,50);
           for i=1:numel(xDetected)
               hold on;
               plot(xDetected(i),yDetected(i),'r+','LineWidth',1,'MarkerSize',5); 
           end
            m=1;

            for i=((ll*numel(circulos))-(numel(circulos)-1)):numel(circulos)*ll
                [x(i),y(i),r(i)] = FindPosCircle(highE,radio,xDetected(circulos(m)),yDetected(circulos(m)));
                m=m+1;
            end
end
       himage=imshow(highE,[]);
       hold on;
       for i=((ll*numel(circulos))-(numel(circulos)-1)):numel(circulos)*ll
           hplot=plot(x(i),y(i),'rx','LineWidth',1,'MarkerSize',5);
       end
       %hold off;
       
       %pause;
       %delete(hplot);
       %delete(himage);
       hfig=get(0,'CurrentFigure'); 
       delete(hfig);
    end      
    file=fopen('new.txt','w');
       rta='n';
        if (strcmpi(rta,'s'))
            for i=1:nimagenes
                if (varios==1)
                    Xizq=Xcr(i)-Tr;
                    Ytop=Ycr(i)-Tr;
                    fprintf(file,'%f\t %f\t %f\n',Xizq+x(i),Ytop+y(i),r(i)); 
                else
                    for m=((i*numel(circulos))-(numel(circulos)-1)):numel(circulos)*i
                        Xizq=Xcr(i)-Tr;
                        Ytop=Ycr(i)-Tr;
                        fprintf(file,'%f\t %f\t %f\n',Xizq+x(m),Ytop+y(m),r(m)); 
                    end    
                end
            end
        else
            for i=1:nimagenes
                if (varios==1)
                    if (concentricos)
                        for m=((i*2)-1):(i*2)-1
                            fprintf(file,'%f\t %f\t %f\t',x(m),y(m),r(m));
                            fprintf(file,'%f\t %f\t %f\n',x(m+1),y(m+1),r(m+1)); 
                        end
                    else
                        fprintf(file,'%f\t %f\t %f\n',x(i),y(i),r(i));
                    end
                else
                    for m=((i*numel(circulos))-(numel(circulos)-1)):numel(circulos)*i
                        fprintf(file,'%f\t %f\t %f\n',x(m),y(m),r(m)); 
                    end
                end
            end
        end
        fclose(file);
end

