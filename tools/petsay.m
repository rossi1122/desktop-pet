function petsay(msg, varargin)
%PETSAY 叫桌面寵物說一句話（寫進桌面寵物資料夾的 say.txt，寵物 2 秒內就會說出來）
%
%   先把 tools 資料夾加進 MATLAB 路徑（只要做一次）：
%       addpath('C:/你的路徑/desktop-pet/tools'); savepath
%
%   用法：
%       petsay('模擬跑完了！')
%       petsay('模擬跑完了！', 'action', 'shine', 'seconds', 10)
%       petsay(sprintf('誤差 %.3g', err))
%
%   action：happy（開心跳一下），或角色自己的動作
%   （大蛇丸 tongue / tail_wiggle / shed、小咪 groom / stretch / knead、齒 brush / shine / shiver）

p = inputParser;
addParameter(p, 'action', '');
addParameter(p, 'seconds', []);
addParameter(p, 'dir', fullfile(fileparts(mfilename('fullpath')), '..'));
parse(p, varargin{:});
o = p.Results;

lines = {};
if ~isempty(o.action)
    lines{end+1} = ['#action=' char(o.action)];
end
if ~isempty(o.seconds)
    lines{end+1} = sprintf('#seconds=%g', o.seconds);
end
lines{end+1} = char(msg);

f = fopen(fullfile(o.dir, 'say.txt'), 'a', 'n', 'UTF-8');   % 接在後面，不會蓋掉還沒讀的話
if f < 0
    error('petsay:open', '打不開 say.txt，請確認資料夾：%s', o.dir);
end
fprintf(f, '%s\n', lines{:});
fclose(f);
end
