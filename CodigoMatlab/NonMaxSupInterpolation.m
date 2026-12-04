function [ output] = NonMaxSupInterpolation( MG, angle, Gx, Gy )
    [row,col] = size(MG);
    output = zeros(row,col);
    Gx=Gx/(max(Gx(:)));
    Gy=Gy/(max(Gy(:)));
    k=1;
    for i=2:row-1 
        for j=2:col-1 
            if (angle(i,j)>=0 && angle(i,j)<=45) || ...
                    (angle(i,j)<-135 && angle(i,j)>=-180)
                yBot = [MG(i,j+1) MG(i+1,j+1)];
                yTop = [MG(i,j-1) MG(i-1,j-1)];
                x_est = abs(Gy(i,j)/MG(i,j)); % y
                %(yBot(2)-yBot(1))*x_est+yBot(1)
                %(yTop(2)-yTop(1))*x_est+yTop(1)
                if (MG(i,j) >= ((yBot(2)-yBot(1))*x_est+yBot(1)) && ...
                    MG(i,j) >= ((yTop(2)-yTop(1))*x_est+yTop(1))) % interpolation
                    output(i,j)= MG(i,j);
                else
                    output(i,j)=0;
                end
            elseif (angle(i,j)>45 && angle(i,j)<=90) || ...
                    (angle(i,j)<-90 && angle(i,j)>=-135)
                yBot = [MG(i+1,j) MG(i+1,j+1)];
                yTop = [MG(i-1,j) MG(i-1,j-1)];
                x_est = abs(Gx(i,j)/MG(i,j));
                if (MG(i,j) >= ((yBot(2)-yBot(1))*x_est+yBot(1)) && ...
                    MG(i,j) >= ((yTop(2)-yTop(1))*x_est+yTop(1)))
                    output(i,j)= MG(i,j);
                else
                    output(i,j)=0;
                end
            elseif (angle(i,j)>90 && angle(i,j)<=135) || ...
                    (angle(i,j)<-45 && angle(i,j)>=-90)
                yBot = [MG(i+1,j) MG(i+1,j-1)];
                yTop = [MG(i-1,j) MG(i-1,j+1)];
                x_est = abs(Gx(i,j)/MG(i,j));
                if (MG(i,j) >= ((yBot(2)-yBot(1))*x_est+yBot(1)) && ...
                    MG(i,j) >= ((yTop(2)-yTop(1))*x_est+yTop(1)))
                    output(i,j)= MG(i,j);
                else
                    output(i,j)=0;
                end
            elseif (angle(i,j)>135 && angle(i,j)<=180) || ...
                    (angle(i,j)<0 && angle(i,j)>=-45)
                yBot = [MG(i,j-1) MG(i+1,j-1)];
                yTop = [MG(i,j+1) MG(i-1,j+1)];
                x_est = abs(Gy(i,j)/MG(i,j));
                if (MG(i,j) >= ((yBot(2)-yBot(1))*x_est+yBot(1)) && ...
                    MG(i,j) >= ((yTop(2)-yTop(1))*x_est+yTop(1)))
                    output(i,j)= MG(i,j);
                else
                    output(i,j)=0;
                end
            end           
        end
    end

    %Gmag = NormalizeMatrix(output);
    %figure; imshow(output);
    %title('Non Maximum Suppression');

end

