function [DGX,DGY]=DerivGauss(E,sigma,wk,wConv,wr)
[nr nc]=size(E);
if nargin < 5
    wr=round(nr/2);
    wc=round(nc/2);
end
if nargin < 4
    wConv=0;
end
if nargin < 3
    wConv=0;
    wk=0;
end

    %// genera kernel derivada gaussiana
	 ds = 0;
     s2 = 2.0*sigma^2;
     n=3*sigma;
     gk=0;
     if sigma<=0
         return
     end
     k=1;
     l=1;
     s=0;
	 for i = -n:n
        gk(k) = exp(-(i^2)/s2);
        s=s+gk(k);
        k=k+1;
     end
     k=1;
     l=1;
     
     
     %s2 = 1.0/(sqrt(2*pi)*sigma^3);
     s2 = 1.0/sigma^2 ;
     for i = -n:n
        gk(k) = gk(k)/s;
        dgk(k)=-s2*i*gk(k);
        k=k+1;
     end
     %nk=2*n+1;
     
     nk = 3.0*sigma ;
     
     DGX=zeros(nr,nc);
     DGY=zeros(nr,nc);
     DGX=Conv2D(E,dgk,gk,nk,nr,nc);
     DGY=Conv2D(E,gk,dgk,nk,nr,nc);
     if wk
         figure;
            subplot (1,2,1), plot(gk);
            subplot (1,2,2), plot(dgk);
     end
     if (wConv)
        figure;
            subplot (1,2,1), plot(DGX(wr,:));
            subplot (1,2,2), plot(DGY(:,wc));
     end
end