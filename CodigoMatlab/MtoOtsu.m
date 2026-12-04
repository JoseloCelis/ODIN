function [umbral]=MtoOtsu(IG, histo)

if nargin < 2
    histo = 0; 
end

[r,c]=find(IG>0);
for i=1:numel(r)
    if (IG(r(i),c(i))>0)
        I(i)=IG(r(i),c(i));
    end
end
[counts, edges]=histcounts(I);
wbin=(edges(2)-edges(1))/2;
xcenters=edges+wbin;
%max(I)
if histo
    %histogram(I)
    figure
    bar (xcenters(1:numel(xcenters)-1), counts);
end
L = numel(counts);
N=sum(counts);
p=counts/N;
i=(1:L);
uT=dot(i,p);

w0=0;
w1=0;
u=0;
maximum=0.0;
for k=1:L
    w0=w0+p(k);
   %wA=wA+p(k);
    w1=1-w0;
   %wB=1-wA;
    u=u+k*p(k);
   %SumA=SumA+k*p(k);
    u0=u/w0;
   %uA=SumA/w0;
    u1=(uT-u)/w1;
   %uB=(uT-u)/w1;
   vB=(w0*w1)*(u1-u0)^2;
   %vB=w0*w1*(uA-uB)^2; 
     if(vB>=maximum)
         umbral=xcenters(k);
         maximum=vB;
     end
end    
utv=w0*u0+w1*u1;
unidad=w0+w1;


%[histCts, xcenters]=imhist(IG);%Calculo de histograma
% total=sum(histCts);%Total de pixeles en la imagen
% %Se inicia las variables del acumulación
% 
% SumA=0;
% wA=0;
% maximum=0.0;
% %
% sum1=dot((0:255),histCts);
% %media=sum1/total;
% for k=1:256
%     %P(A)
%     wA=wA+histCts(k);
%     if(wA==0)
%         continue;
%     end
%     %P(B)
%     wB=total-wA;
%     if(wB==0)
%         break;
%     end
%     %Se calcula media para la clase A
%     SumA=SumA+(k-1)*histCts(k);
%     mA=SumA/wA;
%     %Se calcula media para clase B
%     mB=(sum1-SumA)/wB;
%     %Se calcula varianza entre clases Ecuación 5.7
%     VE=wA*wB*(mA-mB)^2;
%     %Se prueba si se ha encontrado el máximo, si es encontrado se guarda en
%     %el umbral
%     if(VE>=maximum)
%         umbral=xcenters(k);
%         maximum=VE;
%     end
%     
% 
% end

%ImF=IG>=umbral;
%imshow(ImF,[]); 
%pause;
end
