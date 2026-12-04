function [X,Y,r]=circle_detector() 
    
    nimagenes=68;geometria=1;color=0;concentricos=0;simple=0;sBordes=0;recursividad=0;rotar=0;
    YTFix=1340;HFix=490;%1677,300,550
    diametro=70;%2620;
    
    j=1;renglon=0;anchos=0;varios=0;index = [];dibuja=1;circulos=1;
   
    %MAX LEVY--------------------------------------------------------------
    radioInt=diametro/2;wCircle=87;%500;89;
        
    opc=questdlg('¿Necesito Ayuda?','Ayuda para el Algoritmo','No','Recortar','Puntos','No');
    if (strcmpi(opc,'recortar'))
        opc=questdlg('¿Especificar ancho?','Recorte','Si','No','Si');
        if (strcmpi(opc,'Si'))
            str=inputdlg({'Ingrese el ancho del recorte'},'Recorte',1);
            WFix=str2double(str);
            cuadrado=questdlg('¿Recorte Cuadrado?','Recorte','Si','No','Si');              
        end    
        rta='r';
    elseif (strcmpi(opc,'Puntos'))
        rta='p';
    elseif (strcmpi(opc,'No'))    
        rta='n';
    end
    
    for ll=1:nimagenes    
        %nombre='';        
        %nombre = strcat('\\servidor\ProyectoSIM3\IADB Project\Circulos INCAL\Horizontal\','circulo',num2str(ll),'.bmp')
        %nombre=strcat('C:\Users\jolopez\Documents\Proyecto IADB\Imagenes\Drive\Reales\Sin Referencia\Circulos\','CENAM_C',num2str(ll+45,'%04.0f'),'.bmp')
        %nombreI = strcat('\\servidor\ProyectoSIM3\IADB Project\Circulos INCAL\Horizontal\CANNY\Bordes filtrados\','circulo',num2str(ll),'.txt')
        %nombre=strcat('\\servidor\ProyectoSIM3\IADB Project\Evaluación de algoritmos\Circulos\Imágenes sintéticas_\Paquete II\','Im20',num2str(ll+9,'%1.0f'),'.bmp')
        
        
        %nombreI=strcat('C:\Users\jolopez\Documents\Proyecto IADB\Imagenes\Jenna\regla 250 mm\','Im20',num2str(ll+9),'-ListaBordesGabor','.txt')
        %nombre=strcat('D:\REGLAS\Pruebas\NPL\3K\','Imag',num2str(ll-1,'%04.0f'),'.bmp')
        %nombre=strcat('D:\REGLAS\Pruebas\NPL\Leitz\','1D_a',num2str(ll+4),'.bmp')
        %nombre=strcat('C:\Users\jolopez\Documents\Google Drive\IADB Project\Imágenes\Reales\Sin Referencia\Lineas\','INTI0',num2str(ll-1),'.bmp')
        nombre=strcat('C:\Users\jolopez\Documents\Proyecto IADB\Imagenes\Jenna\regla 250 mm\','ptb250_cb',num2str(ll),'.bmp')
        
        if strcmpi(nombre,'')==0
            %Im =rgb2gray(imread(nombre));
            Im =imread(nombre);
            if rotar
                 Im = imrotate(Im,90);
            end
            himage=figure; imshow(Im);
            [nr, nc]=size(Im);
        end
        
        
        if (strcmpi(rta,'p'))
            PUNTOS=ginput(3);
        elseif (strcmpi(rta,'r'))
            if (strcmpi(opc,'No'))    
                [Im, Xizq(ll), yTop(ll), HFix, WFix] = RecortarIM(Im, nombre); 
                YTFix=yTop(ll);
                XTFix=Xizq(ll);
                renglon=round(HFix/2);
                columna=round(WFix/2);
                %WFix=input('Ingrese el ancho: ');
            else
                if (strcmpi(cuadrado,'Si'))
                    [Im, Xizq(ll), yTop(ll)] = RecortarIM(Im, nombre, WFix); 
                    YTFix=yTop(ll);
                    XTFix=Xizq(ll);
                    renglon=round(YTFix+(WFix-1)/2);
                    columna=round(XTFix+(WFix-1)/2);
                else
                    [Im, Xizq(ll), yTop(ll)] = RecortarIM(Im, nombre, WFix ,HFix, YTFix); 
                    XTFix=Xizq(ll);
                    renglon=round(YTFix+(HFix-1)/2);
                    columna=round(XTFix+(WFix-1)/2);
                end
            end
            [nrR, ncR]=size(Im); 
        else
            YTFix=1;
            XTFix=1;
            renglon=nr/2;
            columna=nc/2;
            %Mask=mascara(nr,nc, 18);
        end
   
        if (sBordes)
            %[puntos0] = soloBordes(nombre);
            puntos0 = load(nombreI);
            %if (geometria)
                gh=zeros(nr,nc);
                gl=zeros(nr,nc);
                for i=1:numel(puntos0(:,2))
                    gh(round(puntos0(i,2)),round(puntos0(i,1)))=1;
                end 
                if recursividad
                    [ highE ] = DThEdgeTrack( gh, umbral);
                else
                    [ highE,lowE ] = EdgeTrack( gh, gl );
                end
                hold on;
                imshow(highE);    
            %end
        else
            %ZernikeMomentos(0,0, nr, nc, Im);
                      
            I=double(Im);
            [Gx, Gy]=DerivGauss(I,2,0,0);
            %imshow(Gx,[]);
            %imshow(Gy,[]);
            [MG, Tetha]=MagFase( Gx, Gy );
            %imshow(MG,[]);
            %pause;
            
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%% Busca Maximos con interpolacion para encontrar umbral mediante Otsu            
                [ Gmax] = NonMaxSupInterpolation(MG, Tetha, Gx, Gy);
                %imshow(Gmax);
                umbral=MtoOtsu(Gmax);
               
                %umbral=0.04
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%% Busca Maximos sin interpolacion dentro de umbrales            
                [ gh, gl ] = NonMaxSupDTh(MG, Tetha, umbral); 
                
                if recursividad
                    [ highE ] = DThEdgeTrack( gh, umbral);
                else
                    [ highE,lowE ] = EdgeTrack( gh, gl );
                end
%             figure; imshow(highE);
%             figure; imshow(gl);
             hmfig = figure;
              %subplot (2,2,1), imshow(gh);
              subplot (1,2,1), imshow(highE);
              subplot (1,2,2), imshow(lowE);
              truesize;
            figure(himage)
            [row,col]=find(highE>0);
            puntos0=[col,row];
            if geometria
                [PuntosIzq, PuntosDer, Parriba, Pabajo, sobran ] = separaPuntos(Gx,Gy, puntos0,umbral,color,1);
            end
            
            if (strcmpi(rta,'r'))
%                 highE=zeros(nr,nc);
                if geometria
                    PuntosIzq(:,1)=Xizq(ll)+PuntosIzq(:,1);
                    PuntosIzq(:,2)=yTop(ll)+PuntosIzq(:,2);
                    PuntosDer(:,1)=Xizq(ll)+PuntosDer(:,1);
                    PuntosDer(:,2)=yTop(ll)+PuntosDer(:,2);
                    for i=1:numel(PuntosIzq(:,1))
                        highE(PuntosIzq(i,2),PuntosIzq(i,1))=1;
                    end
                    for i=1:numel(PuntosDer(:,1))
                        highE(PuntosDer(i,2),PuntosDer(i,1))=1;
                    end
                    if anchos
                        Parriba(:,1)=Xizq(ll)+Parriba(:,1);
                        Parriba(:,2)=yTop(ll)+Parriba(:,2);
                        Pabajo(:,1)=Xizq(ll)+Pabajo(:,1);
                        Pabajo(:,2)=yTop(ll)+Pabajo(:,2);
                        for i=1:numel(Parriba(:,1))
                            highE(Parriba(i,2),Parriba(i,1))=1;
                        end
                        for i=1:numel(Pabajo(:,1))
                            highE(Pabajo(i,2),Pabajo(i,1))=1;
                        end
                    end
                    if (numel(sobran))
                        sobran(:,1)=Xizq(ll)+sobran(:,1);
                        sobran(:,2)=yTop(ll)+sobran(:,2);
                        for i=1:numel(sobran(:,1))
                            highE(sobran(i,2),sobran(i,1))=1;
                        end
                    end 
                    %imshow(highE);
                else
%                     puntos0(:,1)=Xizq(ll)+puntos0(:,1);
%                     puntos0(:,2)=yTop(ll)+puntos0(:,2);
%                     for i=1:numel(row)
%                         highE(puntos0(i,2),puntos0(i,1))=1;
%                     end
                    imshow(highE);
                end     
            end             
        end

        if (geometria==0)
            if (strcmpi(rta,'p'))
                [ xyr ]=Circulo_3P( PUNTOS );
                [ puntos ] = findCircle(puntos0,xyr(3),xyr(1),xyr(2),1);
                %Mask=mascara(nr,nc, 18);
            else
                if (diametro)
                    if (concentricos)
                        [xDetected,yDetected,~,Accumulator] = houghCircles(highE,radioInt);
                        [filtrados] = findCircle(puntos0,radioInt,xDetected,yDetected,1);
                        circles{1} = filtrados;
                        [filtrados] = findCircle(puntos0,(radioInt)+wCircle,xDetected,yDetected,1);
                        circles{2} = filtrados;
                       
                        circulos=2;
                    else
                        [xDetected, yDetected, circulos, Accumulator] = houghCircles(highE,diametro/2,.8);
                         for i=1:circulos
                            [filtrados] = findCircle(puntos0,diametro/2,xDetected(i),yDetected(i),1);
                            circles{i} = filtrados;
                            
                         end
                    end
                    puntos = [1,1];
                    %puntos=circles{1};
                else    
                        [ puntos ] = findCircle(puntos0, 1);
                end                        
            end
            %save(strcat('\\servidor\ProyectoSIM3\IADB Project\Circulos INCAL\Horizontal-2\','circulo',num2str(ll,'%1.0f'),'.txt'),'highE','-ascii');
            %[xDetected,yDetected,Accumulator] = transHough(highE,50,25);                
            %Escribe(geometria, ll, highE, nombre);  
            %Escribe(geometria, ll, highE, nombre, puntos0); 
            
            if (puntos(1,1))
            %%%%%%%%%%%%%%   seguidor
                %%[ MG, sEdges, wEdges] = DThEdgeTrack seguidor(gh, puntos, 0.5)
                %%[highEdges] = Track(gh)
                %%[ highE,lowE ] = EdgeTrack( gh, gl );
                %%imshow(highE);
            %%%%%%%%%%%%%%
            c=1;
            while c <= circulos 
                puntos=circles{c};
                %[y(ll),x(ll),r(ll), puntos]=Circulo(puntos, highE);
                if (simple)
                    [y(varios+c),x(varios+c),r(varios+c)]=Circulo_simple( puntos )%% MINIMOS CUADRADOS SIMPLE
                else
                    [ x(varios+c),y(varios+c),r(varios+c),puntosF, pv(varios+c) ] = Circulo2(puntos,puntos0);
                end
                c=c+1;
%%%%%%%%%%%%%%%%   Pinta puntos despues de ajuste
                hold on;
                plot(puntosF(:,1), puntosF(:,2),'g.','LineWidth',1,'MarkerSize',2);
%%%%%%%%%%%%%%%%
            end 
            %if circulos>1
                varios=varios+circulos;
                index = [index; [ll ll+circulos]];
            %end    
            else
                x(ll)=0;y(ll)=0;r(ll)=0;
            end 
            
        else
             if dibuja
                if (numel(PuntosIzq))
                    hold on;
                    plot(PuntosIzq(:,1),PuntosIzq(:,2),'c.','LineWidth',1,'MarkerSize',2);
                end
                if (numel(PuntosDer))
                    hold on;
                    plot(PuntosDer(:,1),PuntosDer(:,2),'y.','LineWidth',1,'MarkerSize',2);
                end
                if anchos
                    if (numel(Parriba))
                        hold on;
                        plot(Parriba(:,1),Parriba(:,2),'m.','LineWidth',1,'MarkerSize',2);
                    end
                    if (numel(Pabajo))
                        hold on;
                        plot(Pabajo(:,1),Pabajo(:,2),'b.','LineWidth',1,'MarkerSize',2);
                    end
                end    
                if (numel(sobran))
                    hold on;
                    plot(sobran(:,1),sobran(:,2),'w.','LineWidth',1,'MarkerSize',1);
                end
            end
            
            if (numel(PuntosIzq))
                [ lineasDetected ] = houghLines( highE, PuntosIzq);
                [PLineas(1,:),r(1),puntosf] = Linea1( PuntosIzq, lineasDetected(1,:));
%%%%%%%%%%%%%%%%   Pinta puntos despues de ajuste
                hold on;
                plot(puntosf(:,1), puntosf(:,2),'w.','LineWidth',1,'MarkerSize',2);
%%%%%%%%%%%%%%%%
            end
            if (numel(PuntosDer))
                [ lineasDetected ] = houghLines( highE, PuntosDer);
                [PLineas(2,:),r(2),puntosf] = Linea1( PuntosDer, lineasDetected(1,:));
%%%%%%%%%%%%%%%%   Pinta puntos despues de ajuste
                hold on;
                plot(puntosf(:,1), puntosf(:,2),'w.','LineWidth',1,'MarkerSize',2);
%%%%%%%%%%%%%%%%
            end
            if anchos
                if (numel(Parriba))
                    [ lineasDetected ] = houghLines( highE, Parriba);
                    [PLineas(3,:),r(3),puntosf] = Linea1( Parriba, lineasDetected(1,:));
%%%%%%%%%%%%%%%%   Pinta puntos despues de ajuste
                    hold on;
                    plot(puntosf(:,1), puntosf(:,2),'w.','LineWidth',1,'MarkerSize',2);
%%%%%%%%%%%%%%%%
                end
                if (numel(Pabajo))
                    [ lineasDetected ] = houghLines( highE, Pabajo);
                    [PLineas(4,:),r(4),puntosf] = Linea1( Pabajo, lineasDetected(1,:));
%%%%%%%%%%%%%%%%   Pinta puntos despues de ajuste
                    hold on;
                    plot(puntosf(:,1), puntosf(:,2),'w.','LineWidth',1,'MarkerSize',2);
%%%%%%%%%%%%%%%%
                end
            end
            %Escribe(geometria, ll, highE, nombre,puntos0);
            %[lineas] = findLineas(highE,nr,15,0.08);%.65
            %[lineas] = findLineas(puntos0,nr,0.3,6);%.65
            %Escribe(geometria, ll, highE, nombre, puntosf);  
                       
            %  parametros(1,1)=4.060000e+02;
            %  parametros(1,2)=0.000000e+00;
            %  parametros(1,3)=6.14023234e-17;
            %  parametros(1,4)=1.000000e+00;
            %  resultados(1,:)=Linea_robusta(puntos0,parametros);
            
            %[ parametros ] = EucSpace([lineas(2,1),lineas(2,3)], 1);       
            
            sumAncho=0;sumAncho1=0;
            renglones=0;
            for i=1:nr
                x1(i)=PLineas(1,1)+(((i-PLineas(1,2))/PLineas(1,4))*PLineas(1,3));
                x2(i)=PLineas(2,1)+(((i-PLineas(2,2))/PLineas(2,4))*PLineas(2,3));
                if (strcmpi(rta,'r')) 
                    if (i>=YTFix && i<=YTFix+HFix)
                        sumAncho=sumAncho+dist_p_recta(x1(i),i,PLineas(2,:));
                        sumAncho1=sumAncho1+(x2(i)-x1(i))+1;
                        renglones=renglones+1;
                    end
                else
                    sumAncho=sumAncho+dist_p_recta(x1(i),i,PLineas(2,:));
                    sumAncho1=sumAncho1+(x2(i)-x1(i))+1;
                    renglones=renglones+1;
                end
            end    
            anchoH(j)=sumAncho/renglones;
            anchoH1(j)=sumAncho1/renglones;
            pr1(j,:)=[x1(renglon) renglon PLineas(1,3) PLineas(1,4) r(1)];
            pr2(j,:)=[x2(renglon) renglon PLineas(2,3) PLineas(2,4) r(2)];

            if (anchos)
                sumAncho=0;sumAncho1=0;
                columnas=0;
                for i=1:nc
                    y1(i)=PLineas(3,2)+(((i-PLineas(3,1))/PLineas(3,3))*PLineas(3,4));
                    y2(i)=PLineas(4,2)+(((i-PLineas(4,1))/PLineas(4,3))*PLineas(4,4));
                    if (strcmpi(rta,'r')) 
                        if (i>=XTFix && i<=XTFix+WFix)
                            sumAncho=sumAncho+dist_p_recta(i,y1(i),PLineas(4,:));
                            sumAncho1=sumAncho1+(y2(i)-y1(i))+1;
                            columnas=columnas+1;
                        end
                    else
                        sumAncho=sumAncho+dist_p_recta(y1(i),i,PLineas(4,:));
                        sumAncho1=sumAncho1+(y2(i)-y1(i))+1;
                        columnas=columnas+1;
                    end
                end    
                anchoV(j)=sumAncho/columnas;
                anchoV1(j)=sumAncho1/columnas;
                pr3(j,:)=[columna y1(columna) PLineas(3,3) PLineas(3,4) r(3)];
                pr4(j,:)=[columna y2(columna) PLineas(4,3) PLineas(4,4) r(4)];
            end
            j=j+1;
        end
            
       if (geometria==0)
           for i=(numel(x)+1)-(circulos):numel(x)
               hold on;
               hplot=plot(x(i),y(i),'g*','LineWidth',1,'MarkerSize',2);
               %pause;
           end
       else
           for i=((ll*2)-1):(ll*2)-1
            line(x1(YTFix:YTFix+renglones-1),(YTFix:YTFix+renglones-1),'Color','r');
            hold on;
            line(x2(YTFix:YTFix+renglones-1),(YTFix:YTFix+renglones-1),'Color','r');
            if anchos
                hold on;
                line((XTFix:XTFix+columnas-1),y1(XTFix:XTFix+columnas-1),'Color','r');
                hold on;
                line((XTFix:XTFix+columnas-1),y2(XTFix:XTFix+columnas-1),'Color','r');
            end
            %hold on;
            %line(lc,(1:nr),'Color','g');
            %pause;
    %       set(himage,'Children',[ajuste1 ajuste2]);
           end 
       end
       hfig=get(0,'CurrentFigure'); 
       pause;
       delete(hfig);
       delete(hmfig);
    end
%%Guarda  
    c=1;%rta='n';
    k = strfind(nombre,'\');
    ultimo=max(k);
    token = nombre(1:ultimo);
    token = strcat(token,'ResultadosNuevos','.txt');
    %file=fopen(token,'w');    
    file=fopen('new.txt','w');
    k=1;
        if (strcmpi(rta,'r'))
            for i=1:nimagenes
                 if (geometria==0)
                    if (varios>1)
                        while (k~=index(i,2))                                    
                                fprintf(file,'%d\t %f\t %f\t %f\t %f\r\n', i, r(k),pv(k),Xizq(i)+x(k),yTop(i)+y(k));
                                k=k+1;
                        end
                        k=i;
                    else
                        fprintf(file,'%f\t %f\t %f\t %f\r\n',r(i),pv(i),Xizq(i)+x(i),yTop(i)+y(i));
                    end        
                else
                    %p1(i,:)=[pr1(i,1) pr1(i,2) pr1(i,3) pr1(i,4) pr1(i,5)];
                    %p2(i,:)=[pr2(i,1) pr2(i,2) pr2(i,3) pr2(i,4) pr2(i,5)];
                    fprintf(file,'%f\t %f\t %f\t %f\t %f\t',pr1(i,:)); 
                    fprintf(file,'%f\t %f\t %f\t %f\t %f\t',pr2(i,:));
                    fprintf(file,'%f\r\n',anchoH(i));    
                    if anchos
                        fprintf(file,'%f\t %f\t %f\t %f\t %f\t',pr3(i,:)); 
                        fprintf(file,'%f\t %f\t %f\t %f\t %f\t',pr4(i,:));
                        fprintf(file,'%f\r\n',anchoV(i));
                    end
                end
            end
        else
            for i=1:nimagenes
                if (geometria==0)
                    if (varios>1)
                        if (concentricos)
                            %for k=((i*2)-1):(i*2)-1
                            k=(i*2)-1;
                            fprintf(file,'%f\t %f\t %f\t %f\t',r(k),pv(k),x(k),y(k));
                            fprintf(file,'%f\t %f\t %f\t %f\r\n',r(k+1),pv(k+1),x(k+1),y(k+1));
                            %end
                        else
                            while (k~=index(i,2))                                    
                                fprintf(file,'%d\t %f\t %f\t %f\t %f\r\n', i, r(k),pv(k),x(k),y(k));
                                k=k+1;
                            end
                            k=i;
                        end
                    else
                        %for j=((i*numel(circulos))-(numel(circulos)-1)):numel(circulos)*i
                            fprintf(file,'%f\t %f\t %f\t %f\r\n',r(i),pv(i),x(i),y(i)); 
                        %end
                    end
                else
                    %p1(i,:)=[pr1(i,1) pr1(i,2) pr1(i,3) pr1(i,4) pr1(i,5)];
                    %p2(i,:)=[pr2(i,1) pr2(i,2) pr2(i,3) pr2(i,4) pr2(i,5)];
                    fprintf(file,'%f\t %f\t %f\t %f\t %f\t',pr1(i,:)); 
                    fprintf(file,'%f\t %f\t %f\t %f\t %f\t',pr2(i,:));
                    fprintf(file,'%f\r\n',anchoH(i));    
                    if anchos
                        fprintf(file,'%f\t %f\t %f\t %f\t %f\t',pr3(i,:)); 
                        fprintf(file,'%f\t %f\t %f\t %f\t %f\t',pr4(i,:));
                        fprintf(file,'%f\r\n',anchoV(i));
                    end
                end
            end
        end
        fclose(file);
        
end 