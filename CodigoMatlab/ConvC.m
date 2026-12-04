function g=ConvC(f,gk,nk,n,ic)
    for i=1:n
        s = 0 ;
        j0 = i - nk;
        if (j0 < 1) 
            j0 = 1;
        end
        j1 = i + nk; 
        if (j1 > n) 
            j1 = n;
        end
        for j=j0:j1
                s=s + f(j,ic)*gk(i-j+nk+1);
        end    
        g(1,i) = s ;
    end
%     if (jc==250)
%         plot(g(1,:));
%     end
%     plot(g(1,:));
end