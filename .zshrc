# Enable Powerlevel10k instant prompt. Should stay close to the top of ~/.zshrc.
# Initialization code that may require console input (password prompts, [y/n]
# confirmations, etc.) must go above this block; everything else may go below.
if [[ -r "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh" ]]; then
  source "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh"
fi

# Lines configured by zsh-newuser-install
HISTFILE=~/.histfile
HISTSIZE=10000
SAVEHIST=10000
ZSH_THEME="powerlevel10k/powerlevel10k"
bindkey -e
# 
bindkey -e
bindkey "^[[1;5C" forward-word
bindkey "^[[1;5D" backward-word
# End of lines configured by zsh-newuser-install

export PATH="$HOME/.local/bin:$PATH"

# ---------------------------------------------------------------------------
# History behaviour
# ---------------------------------------------------------------------------
setopt HIST_IGNORE_ALL_DUPS      # don't keep duplicate commands in history
setopt HIST_IGNORE_SPACE         # commands starting with a space aren't saved
setopt HIST_REDUCE_BLANKS        # trim superfluous whitespace
setopt HIST_VERIFY               # expand !! etc. into the line instead of running
setopt SHARE_HISTORY             # share history live between running shells
setopt EXTENDED_HISTORY          # record timestamps

# ---------------------------------------------------------------------------
# Prefix-based history search on the arrow keys
#   type the start of a command, press Up/Down to cycle matching history
# ---------------------------------------------------------------------------
autoload -Uz up-line-or-beginning-search down-line-or-beginning-search
zle -N up-line-or-beginning-search
zle -N down-line-or-beginning-search

bindkey '^[[A' up-line-or-beginning-search      # Up
bindkey '^[[B' down-line-or-beginning-search    # Down
bindkey '^P'   up-line-or-beginning-search      # Ctrl-P
bindkey '^N'   down-line-or-beginning-search    # Ctrl-N

# terminfo variants (application keypad mode, tmux, etc.)
[[ -n ${terminfo[kcuu1]} ]] && bindkey "${terminfo[kcuu1]}" up-line-or-beginning-search
[[ -n ${terminfo[kcud1]} ]] && bindkey "${terminfo[kcud1]}" down-line-or-beginning-search

# incremental history search: Ctrl-R / Ctrl-S
bindkey '^R' history-incremental-search-backward
bindkey '^S' history-incremental-search-forward

# ---------------------------------------------------------------------------
# Completion system
# ---------------------------------------------------------------------------
autoload -Uz compinit && compinit
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}'   # case-insensitive

# ---------------------------------------------------------------------------
# fish-style inline autosuggestions from history (optional plugin)
# ---------------------------------------------------------------------------
if [[ -r /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh ]]; then
  source /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh
  ZSH_AUTOSUGGEST_STRATEGY=(history completion)
fi
if [[ -r /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh ]]; then
  source /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
fi

eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv zsh)"

# clipboard: Wayland session needs wl-copy; xclip only writes the (X)Wayland
# clipboard which native apps do not read. Falls back to xclip on plain X.
if [[ "$XDG_SESSION_TYPE" == "wayland" ]] && (( $+commands[wl-copy] )); then
  alias copy="wl-copy"
  alias paste="wl-paste"
else
  alias copy="xclip -selection clipboard"
  alias paste="xclip -selection clipboard -o"
fi
alias kubectl="kubecolor"
alias nv="nvim"

# bun completions
[ -s "$HOME/.bun/_bun" ] && source "$HOME/.bun/_bun"

# bun
export BUN_INSTALL="$HOME/.bun"
export PATH="$BUN_INSTALL/bin:$PATH"
export PATH="/opt/nvim/bin:$PATH"
export PATH=$PATH:/usr/local/go/bin:$HOME/go/bin
source ~/powerlevel10k/powerlevel10k.zsh-theme

[[ -r ~/.zshrc.local ]] && source ~/.zshrc.local


alias c="export HTTPS_PROXY=\"http://127.0.0.1:10808\";export HTTP_PROXY=\"http://127.0.0.1:10808\";claude;"

# To customize prompt, run `p10k configure` or edit ~/.p10k.zsh.
[[ ! -f ~/.p10k.zsh ]] || source ~/.p10k.zsh
___MY_VMOPTIONS_SHELL_FILE="${HOME}/.jetbrains.vmoptions.sh"; if [ -f "${___MY_VMOPTIONS_SHELL_FILE}" ]; then . "${___MY_VMOPTIONS_SHELL_FILE}"; fi

#THIS MUST BE AT THE END OF THE FILE FOR SDKMAN TO WORK!!!
export SDKMAN_DIR="$HOME/.sdkman"
[[ -s "$HOME/.sdkman/bin/sdkman-init.sh" ]] && source "$HOME/.sdkman/bin/sdkman-init.sh"
