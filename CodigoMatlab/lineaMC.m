function [ param ] = lineaMC( ppp )
%def linea_MC(ppp):
%
    [nr nc] = size(ppp);
    %nr,nc=ppp.shape
    %%pppt=zeros(nr,nc);
    pppt=ppp;
    Xt=sum(pppt(:,1))/nr;
    Yt=sum(pppt(:,2))/nr;
    pppt(:,1)=pppt(:,1)-Xt;
    pppt(:,2)=pppt(:,2)-Yt;
    [u,s,v]=svd(pppt);
    %u,s,v=np.linalg.svd(pppt)
    %#print('s',s,'v',v)
    %param=zeros(1,4);
    param(1,1)=Xt;
    param(1,2)=Yt;
    %s(1,1)
    %s(2,2)
    if (s(1,1)>s(2,2))
        param(1,3)=v(1,1);
        param(1,4)=v(2,1);
    else
        param(1,3)=v(1,2);
        param(1,4)=v(2,2);
    end
    %return param


end

