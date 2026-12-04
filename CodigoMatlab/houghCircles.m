function [x0detected,y0detected,n,Accumulator] = houghCircles(Imbinary,r,thres,dist)

if nargin < 4
    dist = 20; % set threshold to default value
end

if dist < 10
    error('HOUGHCIRCLE:: Distance value must be bigger or equal to 10 px');
end

if nargin < 3
    thres = .5; % set threshold to default value
end

if thres < .5
    error('HOUGHCIRCLE:: Treshold value must be bigger or equal to .5');
end

%Votación
Accumulator = zeros(size(Imbinary)); % initialize the accumulator
AccumulatorbinaryMax = zeros(size(Imbinary)); % initialize the accumulator
[yIndex xIndex] = find(Imbinary); % find x,y of edge pixels
numRow = size(Imbinary,1); % number of rows in the binary image
numCol = size(Imbinary,2); % number of columns in the binary image
r2 = r^2; % square of radius, to prevent its calculation in the loop
k=0;suma=0;l=1;
for cnt=1:numel(xIndex)
    for angle = 0:pi/180:2*pi
        a=round(xIndex(cnt)-(r*cos(angle)));
            b=round(yIndex(cnt)-(r*sin(angle)));
            if (a < numCol && a >= 1 && b < numRow && b >= 1)
            %plot(a,b,'r.','LineWidth',1,'MarkerSize',1); 
            %hold on;
            %if (sqrt((xIndex(cnt)-a)^2+(yIndex(cnt)-b)^2)==r)
                Accumulator(b,a) = Accumulator(b,a)+1;
                k=k+1;
            %end
            end 
            
    end
end

  %figure; imshow(Accumulator,[]);
  %pause;

peaks = houghpeaks(Accumulator,1);

% Finding local maxima in Accumulator
y0detect = []; x0detect = [];
AccumulatorbinaryMax = imregionalmax(Accumulator);

[Potential_y0 Potential_x0] = find(AccumulatorbinaryMax == 1);
Accumulatortemp = Accumulator - max(Accumulator(:))*thres;
for cnt = 1:numel(Potential_y0)
    if Accumulatortemp(Potential_y0(cnt),Potential_x0(cnt)) >= 0
        y0detect = [y0detect;Potential_y0(cnt)];
        x0detect = [x0detect;Potential_x0(cnt)];
    end
end
n=0;
done=false;
while ~done 
    k=1;n=1;
    x0detected=x0detect(1);
    y0detected=y0detect(1);
    clearvars xdetected;
    clearvars ydetected;
    for i=2:numel(x0detect)
        if (abs(x0detect(i)-x0detect(i-1))>dist || abs(y0detect(i)-y0detect(i-1))>dist)
            xdetected(n)=round(x0detected/k);
            ydetected(n)=round(y0detected/k);
            k=1;n=n+1;
            x0detected=x0detect(i);
            y0detected=y0detect(i);
        else
            x0detected=x0detected+x0detect(i);
            y0detected=y0detected+y0detect(i);
            k=k+1;
        end
    end
    if (n == numel(x0detect))
        xdetected(n)=round(x0detected/k);
        ydetected(n)=round(y0detected/k);
        done=true;
    else
        xdetected(n)=x0detect(i);
        ydetected(n)=y0detect(i);
        picos=[ydetected.', xdetected.'];
        picos0=picos;
        [picos, idx] = sort(picos0(:,1));
        picos = [picos picos0(idx,2)];
        x0detect=picos(:,2);
        y0detect=picos(:,1);
        done=false;
    end
end
if (k == numel(x0detect))
    x0detected=xdetected(n);
    y0detected=ydetected(n);
else
    x0detected=picos(:,2);
    y0detected=picos(:,1);
end
end
