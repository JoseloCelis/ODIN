function [ momento ] = ZernikeMomentos( n, m, N, M, I )
%UNTITLED2 Summary of this function goes here
%   Detailed explanation goes here
Zr = 0;
Zi = 0;
cnt = 0; 
i = 1; j = 1;
kernel=zeros(5,5);
for j=0:N-1
    for i=0:M-1
for y=-1:1/5:1
   for x=-1:1/5:1
        p=sqrt(x^2+y^2);
        if p<=1 
            radial = PolinomiosRadial(p, n, m);
            %kernel(i,j) = radial; 
            %i=i+1;
            theta = atan (y/x);
            Zr = Zr + I(i,j) * radial * cos (m * theta);
            Zi = Zi + I(i,j) * radial * sin (m * theta);
            cnt = cnt + 1;
        end
    end
     %j=j+1;
end
    end
end

momento = (n+1)/cnt*(Zr + Zi);
end

