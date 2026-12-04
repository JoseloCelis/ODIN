function [X,Y,r]=canny_detector2() 
    %I = rgb2gray(imread('\\jcelis\REGLAS\Servicio Calibracion Bancada\Servicios de Calibración 2016\164958 - Regla 500 mm 0.1 TECNOVAMET Serie\Tec-1-1-00\Imag0009.bmp'));
    %I = (imread('D:\Respaldo Cgalvan\Carlos Galvan H\Servicios Bancada\170657 - Barras Opticas Pintura y Estampados\SZ0786-1f00\Imag0000.bmp'));
    %I = (imread('\\jcelis\REGLAS\Servicio Calibracion Bancada\Servicios de Calibración 2016\162081 - Barras Opticas 2000 mm VW\BARRA-W098\098-1\Imag0000.bmp'));
    for ll=0:1
        %nombre=strcat('D:\DIMENSIONAL\Escalas_Opticas\Circulos\Panel\','Imag',num2str(ll,'%04.0f'),'.bmp')
        %nombre='D:\DIMENSIONAL\Escalas_Opticas\Circulos\Panel\Imag0000.bmp'
       
        %nombre='C:\Users\jolopez\Documents\Proyecto IADB\Escalas_Opticas\Circulos\Panel\Imag0004.bmp';
        %I = rgb2gray(imread(nombre));
        
        nombre='C:\Users\jolopez\Documents\Proyecto IADB\Imagenes Lalo\171265_P_compansación\N_0001.bmp';
        Im =imread(nombre);
        I = RecortarIM(Im);  
              
        imshow(I);
        pause;
        I=double(I);
        [nr, nc]=size(I);
        [Gx, Gy]=DerivGauss(I,7);
        G=sqrt(Gx.*Gx+Gy.*Gy);
        G=G/(max(G(:)));
        imwrite(G,'C:\Users\jolopez\Documents\Proyecto IADB\Imagenes Lalo\recorte.bmp')
        Tetha=atan2(Gy,Gx)*180/pi;
        imshow(G,[]);
        pause;

        NonMax=zeros(nr,nc);
        gnl=zeros(nr,nc);
        gnh=zeros(nr,nc);
        thresh=0.4;
        uthresh=thresh;
        lthresh=thresh*thresh;
        
        if(uthresh>1.0)
            uthresh=1;
        end

        for i=2:nr  - 1
            for j = 2:nc - 1
                Tangent=Tetha(i,j);
                if (Tangent<0)
                    Tangent=360+Tangent;
                end

                %Horizontal
                if (Tangent>337.5)||(Tangent<=22.5)||((Tangent>157.5)&&(Tangent<=202.5))
                    if ((G(i,j) > G(i,j+1)) && (G(i,j) > G(i,j-1)))
                        if(G(i,j)>=lthresh)
                            if(G(i,j)>=uthresh)
                                gnh(i,j)=1;
                            else
                                gnl(i,j)=1;
                            end
                        end
                    end
                end

                %45 grados
                if (((Tangent>=22.5)&&(Tangent<67.5))||((Tangent>202.5)&&(Tangent<=247.5)))
                    if ((G(i,j) > G(i+1,j+1)) && (G(i,j) > G(i-1,j-1)))
                        if(G(i,j)>=lthresh)
                            if(G(i,j)>=uthresh)
                                gnh(i,j)=1;
                            else
                                gnl(i,j)=1;
                            end
                        end
                    end
                end

                %90 grados
                if (((Tangent>67.5)&&(Tangent<=112.5))||((Tangent>247.5)&&(Tangent<=292.5)))
                    if ((G(i,j) > G(i+1,j)) && (G(i,j) > G(i-1,j)))
                        if(G(i,j)>=lthresh)
                            if(G(i,j)>=uthresh)
                                gnh(i,j)=1;
                            else
                                gnl(i,j)=1;
                            end
                        end
                    end
                end

                 %135 grados
                if (((Tangent>112.5)&&(Tangent<=157.5))||((Tangent>292.5)&&(Tangent<=337.5)))
                    if ((G(i,j) > G(i-1,j+1)) && (G(i,j) > G(i+1,j-1)))
                        if(G(i,j)>=lthresh)
                            if(G(i,j)>=uthresh)
                                gnh(i,j)=1;
                            else
                                gnl(i,j)=1;
                            end
                        end
                    end
                end

            end
        end

       imshow(gnl,[]); 
       pause
       imshow(gnh,[]); 
       pause
       [row,col]=find(gnh>0);
        for t=1:1:size(col)
            if(gnl(row(t)+1,col(t))>0)
                gnh(row(t)+1,col(t))=1;
                gnl(row(t)+1,col(t))=0;
            end
            if(gnl(row(t),col(t)+1)>0)
                gnh(row(t),col(t)+1)=1;
                gnl(row(t),col(t)+1)=0;
            end
            if(gnl(row(t)+1,col(t)+1)>0)
                gnh(row(t)+1,col(t)+1)=1;
                gnl(row(t)+1,col(t)+1)=0;
            end
            if(gnl(row(t)-1,col(t)-1)>0)
                gnh(row(t)-1,col(t)-1)=1;
                gnl(row(t)-1,col(t)-1)=0;
            end
            if(gnl(row(t)+1,col(t)-1)>0)
                gnh(row(t)+1,col(t)-1)=1;
                gnl(row(t)+1,col(t)-1)=0;
            end
            if(gnl(row(t)-1,col(t)+1)>0)
                gnh(row(t)-1,col(t)+1)=1;
                gnl(row(t)-1,col(t)+1)=0;
            end
            if(gnl(row(t)-1,col(t))>0)
                gnh(row(t)-1,col(t))=1;
                gnl(row(t)-1,col(t))=0;
            end
            if(gnl(row(t),col(t)-1)>0)
                gnh(row(t),col(t)-1)=1;
                gnl(row(t),col(t)-1)=0;
            end
    end
        
        
        
        [row,col]=find(gnh>0);
        [X,Y,r]=Circulo([row,col]);
        %[X(ll+1),Y(ll+1),r(ll+1)]=Circulo([row,col]);
        imshow(gnl,[]); 
        pause;
        imshow(gnh,[]); 
        pause;
end 