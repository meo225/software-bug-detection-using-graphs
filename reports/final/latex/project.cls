\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{hcmuit-thesis}
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{memoir}}
\ProcessOptions\relax
\LoadClass[12pt,a4paper]{memoir}

% Require package
\RequirePackage{anyfontsize,mathptmx}
\RequirePackage[T5]{fontenc}
\RequirePackage{geometry,graphicx,indentfirst,setspace}
\RequirePackage{tikz}
\RequirePackage[center]{caption}
\RequirePackage{fancyhdr,hyperref}
\hypersetup{urlcolor=blue,linkcolor=black,citecolor=black,colorlinks=true} 
\RequirePackage[vietnamese,english]{babel}

% Set command to provide param 
\newcommand{\@upperuniname}{}
\newcommand{\upperuniname}[1]{\renewcommand{\@upperuniname}{#1}}
\newcommand{\@uniname}{}
\newcommand{\uniname}[1]{\renewcommand{\@uniname}{#1}}
\newcommand{\@deptname}{}
\newcommand{\deptname}[1]{\renewcommand{\@deptname}{#1}}
\newcommand{\@reporttype}{ĐỒ ÁN CHUYÊN NGÀNH}
\newcommand{\reporttype}[1]{\renewcommand{\@reporttype}{#1}}
\newcommand{\@stumajor}{}
\newcommand{\stumajor}[1]{\renewcommand{\@stumajor}{#1}}
\renewcommand{\@title}{}
\newcommand{\@titleen}{}
\newcommand{\titleen}[1]{\renewcommand{\@titleen}{#1}}
\newcommand{\@defcouncil}{Council}
\newcommand{\defcouncil}[1]{\renewcommand{\@defcouncil}{#1}}
\newcommand{\@supervisor}{}
\newcommand{\supervisor}[1]{\renewcommand{\@supervisor}{#1}}
\newcommand{\@supervisorname}{}
\newcommand{\supervisorname}[1]{\renewcommand{\@supervisorname}{#1}}
\newcommand{\@secretary}{Secretary}
\newcommand{\secretary}[1]{\renewcommand{\@secretary}{#1}}
\newcommand{\@instruction}{GIẢNG VIÊN HƯỚNG DẪN}
\newcommand{\instruction}[1]{\renewcommand{\@instruction}{#1}}
\newcommand{\@stuname}{}
\newcommand{\stuname}[1]{\renewcommand{\@stuname}{#1}}
\newcommand{\@stunamewithid}{}
\newcommand{\@reporttypetitle}{BÁO CÁO ĐỒ ÁN MÔN HỌC}
\newcommand{\stunamewithid}[1]{\renewcommand{\@stunamewithid}{#1}}
\newcommand{\@reportplace}{TP. HỒ CHÍ MINH}
\newcommand{\reportplace}[1]{\renewcommand{\@reportplace}{#1}}
\newcommand{\@reporttime}{}
\newcommand{\reporttime}[1]{\renewcommand{\@reporttime}{#1}}


\renewcommand{\headrulewidth}{0.3pt}
\renewcommand{\footrulewidth}{0pt}
\renewcommand{\large}{\fontsize{15}{15}\selectfont}
\renewcommand{\Large}{\fontsize{20}{20}\selectfont}
\renewcommand{\arraystretch}{1.2}
\usetikzlibrary{calc}
\geometry{
  paper=a4paper,
  left=3cm,
  right=2cm,
  vmargin=2cm,
  includeheadfoot=true,
  headheight=30pt
}
\OnehalfSpacing
\raggedbottom

% Set depth of numbering for sections and table of contents
\setsecnumdepth{subsection}
\settocdepth{subsection}

% Set numwidths
\setlength{\cfttablenumwidth}{3em}
\setlength{\cftfigurenumwidth}{3em}
\AtBeginDocument{\renewcommand*\bibname{Tài liệu tham khảo}}

\hypersetup{
  colorlinks=true,
  linkcolor=black,
  citecolor=blue,
  urlcolor=blue
}

\pagestyle{fancy}
\fancyhf{}

%Second Cover page (theo mẫu Word của trường: khung xanh, logo, thông tin nhóm)
\definecolor{uitblue}{HTML}{215E99}
\newcommand{\@coverinfo}{}
\newcommand{\coverinfo}[1]{\renewcommand{\@coverinfo}{#1}}
\def\coverpage{
  \pagestyle{empty}
  \begin{tikzpicture}[remember picture,overlay]
    \draw[uitblue,line width=0.6pt]($(current page.north west)+(1.55cm,-1.55cm)$) rectangle ($(current page.south east)+(-1.55cm,1.55cm)$);
    \draw[uitblue,line width=3pt]($(current page.north west)+(1.85cm,-1.85cm)$) rectangle ($(current page.south east)+(-1.85cm,1.85cm)$);
  \end{tikzpicture}
  \vspace*{-2\baselineskip}
  \begin{center}
    {\bfseries\large \uppercase{\@uniname}, ĐHQG-HCM}\\[6pt]
    {\bfseries\large \uppercase{\@deptname}}\\[1.0cm]
    \includegraphics[height=4.3cm]{graphics/brand/uit-logo.png}\\[1.1cm]
    {\bfseries\fontsize{17}{22}\selectfont \uppercase{\@reporttypetitle}}\\[10pt]
    {\bfseries\fontsize{14}{19}\selectfont ĐỀ TÀI:\\ \parbox[t]{0.88\linewidth}{\centering\uppercase{\@title}}}
  \end{center}
  \vfill
  \begin{flushleft}
    \hspace*{1.0cm}\begin{minipage}{0.86\linewidth}
    \@coverinfo
    \end{minipage}
  \end{flushleft}
  \vspace*{0.8cm}
  \normalsize
  \cleardoublepage
  \pagestyle{fancy}
}

\providecommand{\phantomsection}{}
\newenvironment{preface}[1]{
  \vspace*{\stretch{2}}
  {\noindent \bfseries \Huge \#1}
  \begin{center}
    \thispagestyle{plain}
    \phantomsection \addcontentsline{toc}{chapter}{\#1}
  \end{center}
}{
  \vspace*{\stretch{5}}
}