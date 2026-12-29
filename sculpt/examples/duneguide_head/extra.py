# the turban opens in an arch over the forehead: the kit cut it straight at one height
piece('turban')['shapes'].append(tube([[.01,-1.3,1.04],[.01,-.72,.89],[.01,-.42,.78]],[.52,.52,.50],op='cut',melt=.03))
remove('earring')
mat('brass','metal','#8A6228','#4A3010','#E0B860',picture=False)
for s_,x_ in(('L',.555),('R',-.515)): pc('earring '+s_,'brass',[ring([x_,-.03,.535],.062,.013,normal=[.75*(1 if x_>0 else -1),-.66,0])],step=.003,outline=False)
mat('hairdark','hair','#2C1C16','#160D0B','#4E3425',picture=False)
pc('hairfill','hairdark',[tube([[.46,.18,.70],[.47,.32,.62],[.38,.47,.57],[.2,.54,.55],[0,.56,.54],[-.2,.54,.55],[-.38,.47,.57],[-.47,.32,.62],[-.46,.18,.70]],[.05,.07,.075,.075,.075,.075,.075,.07,.05])],outline=False)
mat('turban','cloth','#413B59','#231B28','#625F8C',trim=3)
