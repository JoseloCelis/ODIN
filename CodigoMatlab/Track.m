function [highEdges] = Track(MG)
%UNTITLED2 Summary of this function goes here
%   Detailed explanation goes here
   % Perform edge tracking by hysteresis
    set(0,'RecursionLimit',10000)
    for i=1:strongIndex-1
        % Find the weak edges that are connected to strong edges and set 
        % them to 1
        MG = FindConnectedWeakEdges(MG, strongEdgesRow(i),strongEdgesCol(i));
    end
    %figure; imshow(MG);
    %title('Edge Tracking Before Clean Up'); 
    
    
    % Remove the remaining weak edges that are not actually edges
    % and is noise instead
    for i=1:weakIndex-1
        if MG(weakEdgesRow(i),weakEdgesCol(i)) ~= 1
            MG(weakEdgesRow(i),weakEdgesCol(i)) = 0;
        end
    end
    %figure; imshow(MG);
    %title('Edge Tracking After Clean Up'); 
    
    
    % Find weak edges that are connected to strong edges and set them to 1
function[Gmag] = FindConnectedWeakEdges(Gmag, row, col)
    for i = -3:1:3
        for j = -3:1:3
            if (row+i > 0) && (col+j > 0) && (row+i < size(Gmag,1)) && ...
                    (col+j < size(Gmag,2)) % Make sure we are not out of bounds
                if (Gmag(row+i,col+j) > 0) && (Gmag(row+i,col+j) < 1)
                    Gmag(row+i,col+j) = 1;
                    Gmag = FindConnectedWeakEdges(Gmag, row+i, col+j);
                end
            end
        end
    end
end
end

