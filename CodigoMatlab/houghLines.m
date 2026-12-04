function [ detected ] = houghLines( Imbinary, puntos, percent, maxDistPx, dibuja )
%Encuentra la líneas con mas votos, separada al menos 30 pixeles

if nargin < 5
    dibuja = 0; 
end

if nargin < 4
    maxDistPx = 30; % Distancia maxima en pixeles
end

if nargin < 3
    percent = 0.6; % set threshold to default value
end

if percent < 0.6 && percent > 0.9
    error('HOUGHLINE:: Treshold value must be between 0.6 and 0.9');
end

if maxDistPx < 30
    error('HOUGHLINE:: Treshold value must be bigger or equal to 35');
end

    
    thetas = -pi/2:pi/360:pi/2;
    [height1 width1] = size(Imbinary); % number of rows in the binary image
    diag_len = ceil(sqrt(width1 * width1 + height1 * height1));   % max_dist
    rhos = linspace(-diag_len, diag_len, diag_len*2);  
    rhos1 = -diag_len:0.5:diag_len; 
%     rhos = np.linspace(-diag_len, diag_len, diag_len * 2+1)
%     
    cos_t = cos(thetas);
    sin_t = sin(thetas);
    num_thetas = numel(thetas);

%     # Hough accumulator array of theta vs rho
   accumulator = zeros(2 * diag_len, num_thetas);
    [y_idxs, x_idxs] = find(Imbinary);  % (row, col) indexes to edges
    x_idxs=puntos(:,1);
    y_idxs=puntos(:,2);
%     #Vote in the hough accumulator
    for i=1:numel(x_idxs)
        x = x_idxs(i);
        y = y_idxs(i);
        for t_idx=1:num_thetas
%             # Calculate rho. diag_len is added for a positive index
            rho = round(x * cos_t(t_idx) + y * sin_t(t_idx)) + diag_len;
            accumulator(rho, t_idx) = accumulator(rho, t_idx)+1;
        end
    end
    
    if dibuja
        figure; imshow(accumulator,[]);
    end
    thresh=max(accumulator(:))*percent;
    
    [row, col] = find(accumulator>=thresh);
    result =[row, col];
    
    result0=result;
    [result, k] = sort(result0(:,1));
    result = [result result0(k,2)];
    
    m=numel(result(:,1));    
    respuesta=zeros(1,3);
    respuesta(:,:)=-999.999;
    datos=[];ro=[];
    k=1;i=1;p=0;idx=1;
    respuesta(1,1)=rhos(result(k,1));
    ro(idx)=rhos(result(k,1));
    datos(idx)=thetas(result(k,2));
    k=k+1;p=p+1;idx=idx+1;
    
done=false;
while ~done    
    while ((k<=m) && abs(rhos(result(k-1,1))-rhos(result(k,1)))<=maxDistPx)
        respuesta(i,1)=respuesta(i,1)+rhos(result(k,1));
        ro(idx)=rhos(result(k,1));
        datos(idx)=thetas(result(k,2));
        k=k+1;p=p+1;idx=idx+1;
    end
  
    if (k <= m)
        respuesta(i,1)=respuesta(i,1)/(p);
        respuesta(i,2)=meanAngles(datos);
        respuesta(i,3)=p;
        DesvStd(i)=std(ro);
        i=i+1;p=0;idx=1;datos=[];ro=[];
        respuesta(i,1)=rhos(result(k,1));
        ro(idx)=rhos(result(k,1));
        datos(idx)=thetas(result(k,2));
        p=p+1;
        respuesta(i,3)=p;
        k=k+1;idx=idx+1;
        done=false;
    else
        if (k==m)
            i=i+1;
            respuesta(i,1)=rhos(result(k,1));
            ro(idx)=rhos(result(k,1));
            datos(p)=thetas(result(k,2));
            respuesta(i,3)=p;
        end
        respuesta(i,1)=respuesta(i,1)/(p);
        DesvStd(i)=std(ro);
        respuesta(i,2)=meanAngles(datos);
        respuesta(i,3)=p;
        done=true;
    end
end

set(0,'RecursionLimit',10);
sigma=max(DesvStd)*2.7;
if numel(respuesta(:,1))
    detected0 = reduce( respuesta, sigma);    
    if numel(detected0(:,1))>1
        [M,I]=max(detected0(:,3));
        detected=detected0(I,:);
    else
        detected=detected0; 
    end    
else
    error('HOUGHLINE:: No se logro encontrar línea');
end    
end

function [promedio] = meanAngles(data, lim)
if nargin < 2
    lim=pi/360; 
end
s=0;c=0;
    if numel(data)>1
        for i=1:numel(data)
             s=s+sin(data(i));
             c=c+cos(data(i));
        end
        s=s/numel(data);c=c/numel(data);
        promedio=atan(s/c);
        if abs(s)<= lim && c <= lim 
            promedio=promedio+pi/2;
        end
        if c<0 
            promedio=promedio+pi; 
        end
%         if s<0 && c>0
%             promedio=promedio+2*pi;
%         end
    else
        promedio=data;
    end
end

function [ detected ] = reduce( detected0, DistPx )

datos=[];cont=1;i=2;done=1;
if numel(detected0(:,1))>1	     
    detected=detected0;
    [detected0, k] = sort(detected(:,3),'descend');
    detected0 = [ detected(k,1) detected(k,2) detected0];
    %[detected0, k] = sort(detected(:,1));
    %detected0 = [ detected0 detected(k,2) detected(k,3) ];
    while done < numel(detected0(:,1)) %&& abs(abs(detected0(i,1))-abs(detected0(i-1,1))) <= DistPx %i < numel(detected0(:,1) 
        j=1;idx=1;
        detected1(j,1)=abs(detected0(1,1));
        datos(idx)=detected0(1,2);
        idx=idx+1;
        detected1(j,3)=detected0(1,3);
        for i=2:numel(detected0(:,1))
            %dif=abs(abs(detected0(i,1))-abs(detected0(i-1,1)))
            if abs(abs(detected0(i,1))-abs(detected0(i-1,1))) <= DistPx
                detected1(j,1)=detected1(j,1)+abs(detected0(i,1));
                datos(idx)=detected0(i,2);
                detected1(j,3)=detected1(j,3)+detected0(i,3);
                idx=idx+1;cont=cont+1;
            else
                detected1(j,1)=detected1(j,1)/cont;
                detected1(j,2)=meanAngles(datos, pi/65);
                j=j+1;cont=1;idx=1;datos=[];
                detected1(j,1)=abs(detected0(i,1));
                datos(idx)=detected0(i,2);
                idx=idx+1;
                detected1(j,3)=detected0(i,3);
            end 
        end
        detected1(j,1)=detected1(j,1)/cont;
        detected1(j,2)=meanAngles(datos,  pi/65);
        if i~=numel(detected1(:,1))
            detected0 = reduce (detected1,DistPx);
        end
        detected=detected0;
        done=numel(detected(:,1));        
    end
    
 else
     detected=detected0;  
 end   
end

