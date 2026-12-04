function [ res ] = Circulo_3P( PUNTOS )
%def Circulo_3P(P1,P2,P3):
% Funcion para un circulo a partir de 3 puntos, recibe los tres puntos y regresa, Centro y radio
    A=zeros(3,3); % initialize A
    %A=np.zeros((3,3))
    A=[PUNTOS(1,1) PUNTOS(1,2) 1; PUNTOS(2,1) PUNTOS(2,2) 1; PUNTOS(3,1) PUNTOS(3,2) 1];
    %A[0,0]=P1[0,0]
    %A[0,1]=P1[0,1]
    %A[0,2]=1
    %A[1,0]=P2[0,0]
    %A[1,1]=P2[0,1]
    %A[1,2]=1
    %A[2,0]=P3[0,0]
    %A[2,1]=P3[0,1]
    %A[2,2]=1
    b=zeros(3,1); % initialize b
    %b=np.zeros((3,1))
    b=[-(PUNTOS(1,1)^2 + PUNTOS(1,2)^2);-(PUNTOS(2,1)^2+PUNTOS(2,2)^2);-(PUNTOS(3,1)^2+PUNTOS(3,2)^2)];
    %b[0]=-(P1[0,0]**2+P1[0,1]**2)
    %b[1]=-(P2[0,0]**2+P2[0,1]**2)
    %b[2]=-(P3[0,0]**2+P3[0,1]**2)
    sol = linsolve(A,b);
    %x = np.linalg.solve(A, b)
    x1=sol(1);
    x2=sol(2);
    x3=sol(3);
    res=[-x1/2;-x2/2;sqrt(abs(x3-((x1/2)^2)-((x2/2)^2)))];
    hold on;
    plot(res(1), res(2),'rX','LineWidth',1,'MarkerSize',5); 
    %Res=np.array([-x[0]/2,-x[1]/2,math.sqrt(abs(x[2]-((x[0]/2)**2)-((x[1]/2)**2)))])
    %return Res
end

