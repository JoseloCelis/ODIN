function f=Conv2D(g,gkr,gkc,nk,nr,nc)
    h=zeros(nr,nc);
    f=zeros(nr,nc);
    for i=1:nr
        temp=ConvR(g,gkr,nk,nc,i);
        h(i,:)=temp;
    end
    for i=1:nc
        temp=ConvC(h,gkc,nk,nr,i);
        f(:,i)=temp;
    end
    
end
