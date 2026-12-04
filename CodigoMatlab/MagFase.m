function [ MGr, angle ] = MagFase( GrX, GrY )
    MGr=sqrt(GrX.*GrX+GrY.*GrY);
    MGr=MGr/(max(MGr(:)));
    angle=atan2(GrY,GrX)*180/pi;


end

