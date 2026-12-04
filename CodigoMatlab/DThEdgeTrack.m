function [ MG ] = DThEdgeTrack( MG, threshold)

    [row, col]=size(MG);
    uthresh=threshold;
    lthresh=threshold*threshold; 
    strongEdgesRow=zeros(row, col);
    weakEdgesRow=zeros(row,col);
    
    strongEdgesRow = zeros(1,row*col); % Keep track of the strong edge row index
    strongEdgesCol = zeros(1,row*col); % Keep track of the strong edge col index
    weakEdgesRow = zeros(1,row*col);  % Keep track of the weak edge row index
    weakEdgesCol = zeros(1,row*col);  % Keep track of the weak edge col index
    strongIndex = 1;
    weakIndex = 1;
    
    
    
    for i=2:row-1 % row
        for j=2:col-1 % col
            if MG(i,j) > uthresh    % Strong edge
                MG(i,j) = 1;
                strongEdgesRow(strongIndex) = i;
                strongEdgesCol(strongIndex) = j;
                strongIndex = strongIndex + 1;
            elseif MG(i,j) < lthresh % No edge
                MG(i,j) = 0;
            else                            % Weak edge
                weakEdgesRow(weakIndex) = i;
                weakEdgesCol(weakIndex) = j;
                weakIndex = weakIndex + 1;
            end
        end
    end
    sEdges=[strongEdgesRow.', strongEdgesCol.'];
    wEdges=[weakEdgesRow.', weakEdgesCol.'];
    %figure; imshow(MG);
    %title('Double Threshold');
    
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

