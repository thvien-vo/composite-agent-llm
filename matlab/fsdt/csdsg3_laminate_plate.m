% Adapted from the CS-DSG3 code by Dr. Nguyễn Sỹ Ngọc (HCMUT, VNU-HCM), used with permission.
function out = csdsg3_laminate_plate(a, b, nx, ny, Am, Bm_lam, Dm, As, h, load_type, q0, bc, alstab)
% CSDSG3_LAMINATE_PLATE  Static FSDT analysis of a flat rectangular laminated plate with CS-DSG3 triangles.
%   Adapted from run_pinched_cylinder.m (CS-DSG3 shell, csdsg3_source/, see README.md): the cell-based smoothed
%   membrane, bending and DSG3 shear matrices are taken unchanged; the isotropic material is replaced by the
%   laminate matrices, the membrane-bending coupling is added, the shell transformation and the drilling dof are
%   removed (flat plate), the assembly is sparse.
%
%   a, b      plate lengths along x and y (m); the plate is [0, a] x [0, b], mid-plane z = 0
%   nx, ny    cells along x and y (each cell = 2 triangles; the diagonal is mirrored about the centre lines)
%   Am, Bm_lam, Dm   laminate A, B, D (3 x 3, SI)
%   As        transverse shear stiffness 2 x 2, rows/columns (xz, yz), shear correction factor included (N/m)
%   h         total thickness (m), used by the DSG3 stabilisation As h^2 / (h^2 + alstab he^2)
%   load_type 'uniform' (q = q0) or 'sine' (q = q0 sin(pi x / a) sin(pi y / b)); q0 in Pa, positive along +z
%   bc        'SS1': x = 0, a: v = w = phi_y = 0;  y = 0, b: u = w = phi_x = 0  (Navier, cross-ply)
%             'SSH': all edges u = v = w = 0 and the rotation along the edge = 0 (hard simple support)
%   alstab    DSG3 stabilisation parameter (0.1 in the original code)
%
%   Dofs per node: u, v, w, phi_x, phi_y with u(z) = u0 + z phi_x, v(z) = v0 + z phi_y, gamma_xz = w,x + phi_x.
%   Returns a struct: node coordinates, U (nnode x 5), w at the node nearest the centre, element connectivity,
%   smoothed (constant per element) membrane strains eps0, curvatures kappa, shear strains gamma, element areas,
%   shear_factor = h^2 / (h^2 + alstab he^2): the shear forces consistent with the stiffness are As * shear_factor * gamma.
    if nargin < 13 || isempty(alstab), alstab = 0.10; end
    t0 = tic;
    nx = double(nx); ny = double(ny);
    % ---------------- mesh ----------------
    [X, Y] = ndgrid(linspace(0, a, nx + 1), linspace(0, b, ny + 1));
    gx = X(:); gy = Y(:);                          % node (i, j) -> i + 1 + j * (nx + 1)
    nid = @(i, j) i + 1 + j * (nx + 1);
    nnode = numel(gx);
    nodes = zeros(2 * nx * ny, 3);
    e = 0;
    for j = 0:ny-1
        for i = 0:nx-1
            p00 = nid(i, j); p10 = nid(i+1, j); p11 = nid(i+1, j+1); p01 = nid(i, j+1);
            if xor(i < nx/2, j < ny/2)             % diagonal p10-p01
                e = e + 1; nodes(e, :) = [p00 p10 p01];
                e = e + 1; nodes(e, :) = [p10 p11 p01];
            else                                   % diagonal p00-p11
                e = e + 1; nodes(e, :) = [p00 p10 p11];
                e = e + 1; nodes(e, :) = [p00 p11 p01];
            end
        end
    end
    nel = size(nodes, 1); ndof = 5; sdof = nnode * ndof;
    keep = [1 2 3 4 5];                            % u v w beta_x beta_y of the 6-dof blocks (drilling removed)

    % ---------------- stiffness (CS-DSG3, sparse triplets) ----------------
    I = zeros(nel * 225, 1); J = I; V = I;
    BM = zeros(3, 15, nel); BB = zeros(3, 15, nel); BS = zeros(2, 15, nel); areas = zeros(nel, 1);
    sfac = zeros(nel, 1);                          % DSG3 stabilisation factor h^2 / (h^2 + alstab he^2)
    for iel = 1:nel
        nd = nodes(iel, :);
        xprime = gx(nd)'; yprime = gy(nd)';
        [Bm, Bb, Bs, area] = smoothed_b(xprime, yprime);
        cols = [keep, keep + 6, keep + 12];
        Bm = Bm(:, cols); Bb = Bb(:, cols); Bs = Bs(:, cols);
        he = max(sqrt(diff([xprime xprime(1)]).^2 + diff([yprime yprime(1)]).^2));
        sfac(iel) = h^2 / (h^2 + alstab * he^2);
        Ds = As * sfac(iel);
        k = (Bm' * Am * Bm + Bm' * Bm_lam * Bb + Bb' * Bm_lam * Bm + Bb' * Dm * Bb + Bs' * Ds * Bs) * area;
        idx = reshape((nd - 1) * ndof + (1:ndof)', 1, []);
        [jj, ii] = meshgrid(idx, idx);
        s = (iel - 1) * 225 + (1:225);
        I(s) = ii(:); J(s) = jj(:); V(s) = k(:);
        BM(:, :, iel) = Bm; BB(:, :, iel) = Bb; BS(:, :, iel) = Bs; areas(iel) = area;
    end
    K = sparse(I, J, V, sdof, sdof);
    K = (K + K') / 2;

    % ---------------- load: consistent nodal forces of the linear triangle, 3-point rule (degree 2) -------------
    F = zeros(sdof, 1);
    L = [2/3 1/6 1/6; 1/6 2/3 1/6; 1/6 1/6 2/3];   % area coordinates of the points, weights 1/3 each
    for iel = 1:nel
        nd = nodes(iel, :);
        xp = L * gx(nd); yp = L * gy(nd);
        if strcmpi(load_type, 'uniform')
            q = q0 * ones(3, 1);
        else
            q = q0 * sin(pi * xp / a) .* sin(pi * yp / b);
        end
        fe = areas(iel) / 3 * (L' * q);           % sum over points of w_p * q_p * N_i(p) * area
        F((nd - 1) * ndof + 3) = F((nd - 1) * ndof + 3) + fe;
    end

    % ---------------- boundary conditions ----------------
    tol = 1e-12 * max(a, b);
    onx = abs(gx) < tol | abs(gx - a) < tol;     % edges x = 0, a
    ony = abs(gy) < tol | abs(gy - b) < tol;     % edges y = 0, b
    dof = @(nodes_mask, c) (find(nodes_mask) - 1) * ndof + c;
    switch upper(bc)
        case 'SS1'
            fixed = [dof(onx, 2); dof(onx, 3); dof(onx, 5); dof(ony, 1); dof(ony, 3); dof(ony, 4)];
        case 'SSH'
            fixed = [dof(onx | ony, 1); dof(onx | ony, 2); dof(onx | ony, 3); dof(onx, 5); dof(ony, 4)];
        otherwise
            error('csdsg3_laminate_plate:bc', 'unknown boundary condition %s', bc);
    end
    fixed = unique(fixed);
    free = setdiff((1:sdof)', fixed);
    U = zeros(sdof, 1);
    U(free) = K(free, free) \ F(free);

    % ---------------- smoothed strains per element ----------------
    eps0 = zeros(nel, 3); kappa = zeros(nel, 3); gamma = zeros(nel, 2);
    for iel = 1:nel
        idx = reshape((nodes(iel, :) - 1) * ndof + (1:ndof)', [], 1);
        ue = U(idx);
        eps0(iel, :) = (BM(:, :, iel) * ue)'; kappa(iel, :) = (BB(:, :, iel) * ue)'; gamma(iel, :) = (BS(:, :, iel) * ue)';
    end
    Un = reshape(U, ndof, [])';
    [~, ic] = min((gx - a/2).^2 + (gy - b/2).^2);
    out = struct('x', gx, 'y', gy, 'U', Un, 'w_center', Un(ic, 3), 'center_node', ic, 'elements', nodes, ...
                 'areas', areas, 'shear_factor', sfac, 'eps0', eps0, 'kappa', kappa, 'gamma', gamma, 'ndof', numel(free), ...
                 'n_elements', nel, 'n_nodes', nnode, 'time_s', toc(t0), ...
                 'strain_energy', 0.5 * U' * K * U, 'load_work', 0.5 * F' * U);
end


function [Bm, Bb, Bs, area] = smoothed_b(xprime, yprime)
% Cell-based smoothed membrane, bending and DSG3 shear matrices (3 x 18, 3 x 18, 2 x 18; 6 dofs per node
% u v w beta_x beta_y theta_z), taken unchanged from run_pinched_cylinder.m (lines 64-103), without the shell
% re-ordering matrix T (flat plate: the internal dofs are used directly).
    area = cal_area(xprime, yprime);
    edof = 18;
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
    Bm = Bm / area; Bb = Bb / area; Bs = Bs / area;   % cell-based smoothing
end
