function [ gnh, gnl ] = NonMaxSupDTh( M, angle, thresh )
    [nr,nc] = size(M);
    gnl=zeros(nr,nc);
    gnh=zeros(nr,nc);
    if(thresh>1.0)
        thresh=1;
    end
    uthresh=thresh;
    lthresh=thresh*thresh;    
    for i=2:nr  - 1
        for j = 2:nc - 1
            dirGradiente=angle(i,j);
            if (dirGradiente<0)
                dirGradiente=360+dirGradiente;
            end
            
    %Horizontal
            if (((dirGradiente>337.5) || (dirGradiente<=22.5)) || ((dirGradiente > 157.5) && (dirGradiente<=202.5)))
                if ((M(i,j) >= M(i,j+1)) && (M(i,j) >= M(i,j-1)))
                   if(M(i,j)>=lthresh)
                        if(M(i,j)>=uthresh)
                            gnh(i,j)=1;
                        else
                            gnl(i,j)=M(i,j);
                        end
                   end
                 end
            end

    %45 grados
            if (((dirGradiente>=22.5)&&(dirGradiente<67.5))|| ((dirGradiente>202.5)&&(dirGradiente<=247.5)))
                if ((M(i,j) > M(i+1,j+1)) && (M(i,j) > M(i-1,j-1)))
                   if(M(i,j)>=lthresh)
                        if(M(i,j)>=uthresh)
                            gnh(i,j)=1;
                        else
                            gnl(i,j)=M(i,j);
                        end
                   end
                end
            end

                %90 grados
                if (((dirGradiente>67.5)&&(dirGradiente<=112.5))||((dirGradiente>247.5)&&(dirGradiente<=292.5)))
                    if ((M(i,j) > M(i+1,j)) && (M(i,j) > M(i-1,j)))
                        if(M(i,j)>=lthresh)
                            if(M(i,j)>=uthresh)
                                gnh(i,j)=1;
                            else
                                gnl(i,j)=M(i,j);
                            end
                        end
                    end
                end

                 %135 grados
                if (((dirGradiente>112.5)&&(dirGradiente<=157.5))||((dirGradiente>292.5)&&(dirGradiente<=337.5)))
                    if ((M(i,j) > M(i-1,j+1)) && (M(i,j) > M(i+1,j-1)))
                        if(M(i,j)>=lthresh)
                            if(M(i,j)>=uthresh)
                                gnh(i,j)=1;
                            else
                                gnl(i,j)=M(i,j);
                            end
                        end
                    end
                end

        end
    end


end

