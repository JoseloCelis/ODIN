function [ M ] = Enmascara( nr, nc, px )
M=zeros(nr,nc);
%px = int8(px);
for i = px : nc-px
    for j = px : nr-px
        M(j,i)=1;
    end
end

end

