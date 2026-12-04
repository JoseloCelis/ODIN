function [param, r, pppt] = Linea_robusta( ppp,param )
%def Linea_robusta(ppp,param):
%
porcentaje=0.2;cotaLim=8;
    [nr nc] = size(ppp);
    %nr,nc=ppp.shape
    k=nr;
    nrp=nr;
    %pppt=zeros(nr,nc);
    cota=20;
    j=1;
    while ((k>nrp*porcentaje) && (cota>cotaLim))
        k=1;
        for i=1:nr
            %dist_p_recta(ppp(i,1),ppp(i,2),param)
            if (dist_p_recta(ppp(i,1),ppp(i,2),param)<=cota)
                pppt(k,:)=ppp(i,:);
                k=k+1;
                res(j)=dist_p_recta(ppp(i,1),ppp(i,2),param);
                j=j+1;
            end
        end
        %#print(pppt[0:k,:])
        if (k>3)
            param=lineaMC(pppt);
        end

        %#print(cota)
        if (nr==nrp)
            nrp=k;
            cota=cota-0.1;
        else
            cota=cota-0.1;
        end
        
        if (k>nrp*porcentaje) && (cota>cotaLim)
            clearvars pppt;
            clearvars res;
            j=1;
        end
    end
if numel(pppt)    
   m=1;n=1;o=1;
    for i=1:numel(pppt(:,1))
        if pppt(i,1) < param(1,1)
            pi(m,:)=res(i);
            m=m+1;
        else
            if pppt(i,1) > param(1,1)
                pd(n,:)=res(i);
                n=n+1;
            else
                p(o,:)=res(i);
                o=o+1;
            end
        end
    end
    if (m==1 && n==1)
        pmin=min(p);pmax=max(p);
    else    
        if m>1
            pmin=max(pi);
        elseif (o>1)
            pmin=min(p);
        else
            pmax=max(pd);
            pmin=min(pd);
        end
        if n>1
            pmax=max(pd);
        elseif (o>1)
            pmax=min(p);
        else
            pmax=max(pi)
            pmin=min(pi)
        end
    end
    r=abs(pmax-pmin);
end
    %#print(pppt[0,:],param,k)
    %return param
end

