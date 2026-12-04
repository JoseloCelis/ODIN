function [ MG, sEdges, wEdges] = DThEdgeTrack(Gmag, puntos, threshold)
    [strongIndex, strongIndexCol]=size(puntos);
    EdgesColGabor = puntos(:,1).';
    EdgesRowGabor = puntos(:,2).';
    [nr, nc]=size(Gmag);
    [strongEdgesRow,strongEdgesCol]=find(Gmag>0);
    strongIndex=numel(strongEdgesRow);
    % Perform double thresholding
%     uthresh=threshold;
%     lthresh=threshold*threshold;
%     strongEdgesRow = zeros(1,row*col); % Keep track of the strong edge row index
%     strongEdgesCol = zeros(1,row*col); % Keep track of the strong edge col index
%     weakEdgesRow = zeros(1,row*col);  % Keep track of the weak edge row index
%     weakEdgesCol = zeros(1,row*col);  % Keep track of the weak edge col index
%     strongIndex = 1;
%     weakIndex = 1;
%     for i=2:h-1 % row
%         for j=2:w-1 % col
%             if Gmag(i,j) > highThreshold    % Strong edge
%                 Gmag(i,j) = 1;
%                 strongEdgesRow(strongIndex) = i;
%                 strongEdgesCol(strongIndex) = j;
%                 strongIndex = strongIndex + 1;
%             elseif Gmag(i,j) < lowThreshold % No edge
%                 Gmag(i,j) = 0;
%             else                            % Weak edge
%                 weakEdgesRow(weakIndex) = i;
%                 weakEdgesCol(weakIndex) = j;
%                 weakIndex = weakIndex + 1;
%             end
%         end
%     end
%     figure; imshow(Gmag);
%     title('Double Threshold'); 
    
    
    % Perform edge tracking by hysteresis
    set(0,'RecursionLimit',10000)
    for i=1:strongIndex-1
        % Find the weak edges that are connected to strong edges and set 
        % them to 1
        
        Gmag = FindConnectedWeakEdges(Gmag, strongEdgesRow(i),strongEdgesCol(i));
    end
    imshow(Gmag);
    title('Edge Tracking Before Clean Up'); 
    
    
    % Remove the remaining weak edges that are not actually edges
    % and is noise instead
    for i=1:weakIndex-1
        if Gmag(weakEdgesRow(i),weakEdgesCol(i)) ~= 1
            Gmag(weakEdgesRow(i),weakEdgesCol(i)) = 0;
        end
    end
    
    % Find weak edges that are connected to strong edges and set them to 1
function[Gmag] = FindConnectedWeakEdges(Gmag, row, col)
    conexion=0;
    %Gmag(row,col) = 0.5;
    for i = -1:1:1
        for j = -1:1:1
            if (row+i > 0) && (col+j > 0) && (row+i < size(Gmag,1)) && (col+j < size(Gmag,2)) % Make sure we are not out of bounds
                if (Gmag(row+i,col+j)==1 )%&& row~=row+i && col~=col+j)
                    %Gmag(row,col) = 0.7;
                    Gmag(row+i,col+j) = 0.7;
                    conexion=conexion+1;
                    imshow(Gmag);
                    Gmag = FindConnectedWeakEdges(Gmag, row+i, col+j);
                else
                    conexion=0;
                end
            end
        end
    end
%     if (conexion<=2)
%         Gmag(row,col) = 0;
%         imshow(Gmag);
%    end
end
    
end

