function [ outputH,outputL ] = EdgeTrack( outputH, outputL )
    [row,col]=find(outputH>0);
    for t=1:numel(col)
        if(outputL(row(t)+1,col(t))>0)
            outputH(row(t)+1,col(t))=1;
            outputL(row(t)+1,col(t))=0;
        end
        if(outputL(row(t),col(t)+1)>0)
            outputH(row(t),col(t)+1)=1;
            outputL(row(t),col(t)+1)=0;
        end
        if(outputL(row(t)+1,col(t)+1)>0)
            outputH(row(t)+1,col(t)+1)=1;
            outputL(row(t)+1,col(t)+1)=0;
        end
        if(outputL(row(t)-1,col(t)-1)>0)
            outputH(row(t)-1,col(t)-1)=1;
            outputL(row(t)-1,col(t)-1)=0;
        end
        if(outputL(row(t)+1,col(t)-1)>0)
            outputH(row(t)+1,col(t)-1)=1;
            outputL(row(t)+1,col(t)-1)=0;
        end
        if(outputL(row(t)-1,col(t)+1)>0)
            outputH(row(t)-1,col(t)+1)=1;
            outputL(row(t)-1,col(t)+1)=0;
        end
        if(outputL(row(t)-1,col(t))>0)
            outputH(row(t)-1,col(t))=1;
            outputL(row(t)-1,col(t))=0;
        end
        if(outputL(row(t),col(t)-1)>0)
            outputH(row(t),col(t)-1)=1;
            outputL(row(t),col(t)-1)=0;
        end
    end
    [row,col]=find(outputL>0);
    for i=1:numel(row)
        if outputL(row(i),col(i)) ~= 1
            outputL(row(i),col(i)) = 1;
        end
    end


end

