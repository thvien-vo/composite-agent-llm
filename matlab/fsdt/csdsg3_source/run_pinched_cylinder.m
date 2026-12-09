% Adapted from the CS-DSG3 code by Dr. Nguyễn Sỹ Ngọc (HCMUT, VNU-HCM), used with permission.
function [wA, energy, gcoord, U, n_side] = run_pinched_cylinder(R, L, t, E, nu, nx, ny, P)
% RUN_PINCHED_CYLINDER  Static analysis of the pinched cylinder with CS-DSG3 shell elements.
%   Refactored from main_Pinched_cylinder_CSDSG3.m (Phung Van Phuc, 2011) into a function
%   so that it can be called repeatedly with new parameters.
%   Defaults are the benchmark values used in the paper.
%   Only square meshes are supported (nx must equal ny), as in the original code.

    if nargin < 1, R  = 300;  end
    if nargin < 2, L  = 600;  end
    if nargin < 3, t  = 3;    end
    if nargin < 4, E  = 3e6;  end
    if nargin < 5, nu = 0.3;  end
    if nargin < 6, nx = 8;    end
    if nargin < 7, ny = nx;   end
    if nargin < 8, P  = 1;    end

    nx = double(nx); ny = double(ny);
    if nx ~= ny
        error('run_pinched_cylinder:mesh', 'Only square meshes are supported: nx must equal ny.');
    end

    % ---------------- mesh ----------------
    n_side = ny + 1;                         % nodes per side
    nnode  = (nx + 1) * (ny + 1);
    gcoord = cylinder_coords(n_side, R, L);

    nodes = zeros(2 * nx * ny, 3);
    e = 0;
    for i = 1:nx
        for j = 1:ny
            e = e + 1; nodes(e, :) = [(ny+1)*i+j, (ny+1)*i+j+1, (ny+1)*(i-1)+j+1];
            e = e + 1; nodes(e, :) = [(ny+1)*i+j, (ny+1)*(i-1)+j+1, (ny+1)*(i-1)+j];
        end
    end
    nel = size(nodes, 1); nnel = 3; ndof = 6;
    sdof = nnode * ndof; edof = nnel * ndof;

    % ---------------- boundary conditions and load ----------------
    [bcdof, bcval] = bcdof_ex2(ndof, nx, ny);
    ff = zeros(sdof, 1);
    ff(6 * n_side - 3) = P / 4;              % quarter of the load (1/8 symmetric model)

    % ---------------- material ----------------
    Dm = fematiso(1, E, nu) * t;             % membrane
    Db = fematiso(1, E, nu) * t^3 / 12;      % bending
    shearm = 0.5 * E / (1.0 + nu);
    shcof  = 5 / 6;
    alstab = 0.10;                           % DSG3 stabilization parameter (paper Eq. 29)

    % rotation re-ordering used by the original code: swaps beta_x / beta_y with a sign change
    Tn = [1 0 0 0 0 0; 0 1 0 0 0 0; 0 0 1 0 0 0; 0 0 0 0 1 0; 0 0 0 -1 0 0; 0 0 0 0 0 1];
    T  = blkdiag(Tn, Tn, Tn);

    % ---------------- stiffness assembly (CS-DSG3) ----------------
    kk = zeros(sdof, sdof);
    for iel = 1:nel
        nd = nodes(iel, :);
        [tr3d, xprime, yprime] = fetransh_3node(gcoord(nd,1), gcoord(nd,2), gcoord(nd,3), nnel);
        area = cal_area(xprime, yprime);
        he   = max(cal_side(xprime, yprime));
        ds   = shearm * shcof * t^3 / (t^2 + alstab * he^2);
        Ds   = [ds 0; 0 ds];

        Bm = zeros(3, edof); Bb = zeros(3, edof); Bs = zeros(2, edof);
        No3 = [sum(xprime)/3, sum(yprime)/3];       % central point O
        le = length(xprime);
        for j = 1:le                                % three sub-triangles
            if j ~= le
                No1 = [xprime(j) yprime(j)]; No2 = [xprime(j+1) yprime(j+1)];
                in1 = j*6 - 5; in2 = j*6 + 1;
            else
                No1 = [xprime(j) yprime(j)]; No2 = [xprime(1) yprime(1)];
                in1 = j*6 - 5; in2 = 1;
            end
            A = abs(0.5 * (No1(1)*No2(2) + No2(1)*No3(2) + No3(1)*No1(2) ...
                         - No1(1)*No3(2) - No2(1)*No1(2) - No3(1)*No2(2)));
            a = No2(1) - No1(1); b = No2(2) - No1(2);
            c = No3(2) - No1(2); d = No3(1) - No1(1);
            cols = [in1:in1+5, in2:in2+5];

            Bm1 = [b-c 0 0 0 0 0; 0 d-a 0 0 0 0; d-a b-c 0 0 0 0] / (2*A);
            Bm2 = [c 0 0 0 0 0; 0 -d 0 0 0 0; -d c 0 0 0 0] / (2*A);
            Bm3 = [-b 0 0 0 0 0; 0 a 0 0 0 0; a -b 0 0 0 0] / (2*A);
            Bmt = repmat(Bm3, 1, le) / le;
            Bmt(:, cols) = Bmt(:, cols) + [Bm1 Bm2];
            Bm = Bm + Bmt * A;

            Bb1 = [0 0 0 b-c 0 0; 0 0 0 0 d-a 0; 0 0 0 d-a b-c 0] / (2*A);
            Bb2 = [0 0 0 c 0 0; 0 0 0 0 -d 0; 0 0 0 -d c 0] / (2*A);
            Bb3 = [0 0 0 -b 0 0; 0 0 0 0 a 0; 0 0 0 a -b 0] / (2*A);
            Bbt = repmat(Bb3, 1, le) / le;
            Bbt(:, cols) = Bbt(:, cols) + [Bb1 Bb2];
            Bb = Bb + Bbt * A;

            Bs1 = [0 0 b-c A 0 0; 0 0 d-a 0 A 0] / (2*A);
            Bs2 = [0 0 c a*c/2 b*c/2 0; 0 0 -d -a*d/2 -b*d/2 0] / (2*A);
            Bs3 = [0 0 -b -b*d/2 -b*c/2 0; 0 0 a a*d/2 a*c/2 0] / (2*A);
            Bst = repmat(Bs3, 1, le) / le;
            Bst(:, cols) = Bst(:, cols) + [Bs1 Bs2];
            Bs = Bs + Bst * A;
        end

        Bm = Bm * T / area; Bb = Bb * T / area; Bs = Bs * T / area;   % cell-based smoothing
        k  = Bb' * Db * Bb * area + Bs' * Ds * Bs * area + Bm' * Dm * Bm * area;
        ke = tr3d' * k * tr3d;
        index = feeldof(nd, nnel, ndof);
        kk(index, index) = kk(index, index) + ke;
    end

    % ---------------- singular drilling dofs ----------------
    for i = 1:sdof
        if abs(kk(i,i)) < 1e-5 && sum(abs(kk(i,:))) < 1e-5
            kk(i,i) = 1;
        end
    end

    % ---------------- apply boundary conditions and solve ----------------
    KK = kk;
    KK(bcdof, :) = 0;
    KK(sub2ind(size(KK), bcdof, bcdof)) = 1;
    ff(bcdof) = bcval;
    U = KK \ ff;

    wA = U(6 * n_side - 3);                  % deflection at point A
    energy = 0.5 * U' * kk * U;              % strain energy
end


function gcoord = cylinder_coords(n_side, R, L)
% Node coordinates of one eighth of the cylinder (from coord.m, with R and L as inputs).
    theta = 90;
    nnode = n_side^2;
    gcoord = zeros(nnode, 3);
    distance  = 0.5 * L / (n_side - 1);
    jumptheta = theta * pi / (180 * (n_side - 1));
    theta1 = jumptheta;
    gcoord(1, :) = [0 0 R];
    k = 1;
    for i = 1:(n_side - 1)
        k = k + n_side;
        l = 2 * R * sin(theta1 / 2);
        gcoord(k, :) = [l*cos(theta1/2), 0.0, R - l*sin(theta1/2)];
        theta1 = theta1 + jumptheta;
    end
    for i = 2:n_side
        jump = 0;
        for j = 1:n_side
            gcoord(i+jump, :) = gcoord(i+jump-1, :) + [0 distance 0];
            jump = jump + n_side;
        end
    end
end