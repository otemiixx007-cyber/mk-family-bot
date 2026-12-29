from kk import kk,lang
import json,re,datetime as dt
D=json.load(open('menu.json',encoding='utf-8'));M=D['menu'];R={r['name']:r for r in D['restaurants']};DL=D['delivery']
def norm(s): return s.lower().translate(str.maketrans('ёәғқңөұүіһ','еагкноууих'))
def money(n): return f'{n:,}'.replace(',',' ')+' ₸'
def now(): return dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).replace(tzinfo=None)
CUISINE={'Wok Point':r'азиат|вок|wok|рамен|ролл|суши','Sarqyt':r'казах|казак|бешбар|беспармак|куырдак|саркыт|sarqyt|улттык',
'AFSONA':r'узбек|озбек|плов|палау|лагман|манты|afsona(?! fam)|афсона','Taksim Fast Food':r'турец|донер|дурум|пиде|taksim|таксим',
'Friday':r'friday|фрайдей|шницел|куриц|тауык','NAN Cakes&Bakes':r'nan\b|выпеч|завтрак|танерт|пекарн|круассан',
"Traveler's Coffee":r'кофе|traveler|паста|десерт','Afsona Family':r'семейн|семь|отбас|afsona fam'}
DISH=['пицц','бешбармак','плов','лагман','манты','донер','дурум','рамен','ролл','бургер','суп','салат','шашлык','паст','торт','куырдак','суши','борщ','хинкал','шаурм','стейк','ананас']
NOTFOOD=r'напит|сусын|чай|кофе|лимонад|кисломол|десерт|соус|хлеб|гарнир|сладост|пахлав|выпечка|компани'
def mains(r,s):
    return sorted([x for x in M if x['restaurant']==r and x['price_kzt']>=1200 and not re.search(NOTFOOD,x['category'].lower())
      and not (s.get('mild') and x['spiciness']=='острое') and (not s.get('dish') or s['dish'] in norm(x['name']))],key=lambda x:x['price_kzt'])
def mins(t): h,m=map(int,t.split(':'));return h*60+m
def fits(t,o,c):
    o,c=mins(o),mins(c);c+=1440 if c<=o else 0;v=t.hour*60+t.minute
    return o<=v<=c or o<=v+1440<=c
def can(r,t,mode):
    if mode=='delivery': return fits(t,DL['opens'],DL['closes'])
    return any(fits(t,b['opens'],b['closes']) for b in R[r]['branches'])
def nearest(r,t,mode):
    t=t.replace(second=0,microsecond=0)
    while not can(r,t,mode): t+=dt.timedelta(minutes=1)
    return t
def build(r,s):
    ms=mains(r,s);n=s.get('people',1);b=s.get('budget')
    if not ms or (b and ms[0]['price_kzt']*n>b): return None
    cart=[];left=b or 4000*n
    for i in range(n):
        share=left//(n-i);ok=[x for x in ms if x['price_kzt']<=share] or ms[:1]
        x=next((y for y in reversed(ok) if y not in cart),ok[-1]);cart.append(x);left-=x['price_kzt']
    return cart
def total(s): return sum(x['price_kzt'] for x in s['cart'])
def lines(c): return '\n'.join(f"• {x['name']} — {money(x['price_kzt'])}" for x in c)
def recommend(s,text):
    named=[r for r,p in CUISINE.items() if re.search(p,text)]
    dish=next((d for d in DISH if d in text),None);note=''
    if 'ананас' in text and not any('ананас' in norm(x['name']+x['description']) for x in M if 'пицц' not in text or 'пицц' in norm(x['name'])): note=('Пиццы' if 'пицц' in text else 'Блюда')+' с ананасами в меню группы я не нашёл. ';dish='пицц' if 'пицц' in text else None
    s.pop('dish',None)
    if dish and dish!='ананас':
        have=[r for r in R if any(dish in norm(x['name']) for x in M if x['restaurant']==r)]
        if not have: return note+f'Такого блюда («{dish}…») в меню группы нет. Назовите кухню: казахская, узбекская, турецкая, азиатская?'
        if named and named[0] not in have: note+=f'В {named[0]} этого нет. Есть в: {", ".join(have)}. '
        named=[r for r in named if r in have] or have;s['dish']=dish
    order=named or (['Afsona Family'] if s.get('kids') else list(R))
    t=now()+dt.timedelta(minutes=60)
    order=sorted(order,key=lambda r:not can(r,t,'delivery'))
    for r in order:
        c=build(r,s)
        if c:
            s.update(rest=r,cart=c,step='offer')
            closed='' if can(r,t,'delivery') else f" Доставка сейчас закрыта, ближайшее время {nearest(r,t,'delivery'):%d.%m %H:%M}."
            spice='\nОстрые позиции по отметке меню исключил, кухня это не подтверждала.' if s.get('mild') else ''
            return f"{note}Советую {r} ({R[r]['cuisine']}, {R[r]['branches'][0]['address']}): подходит под ваш запрос{' и бюджет' if s.get('budget') else ''}.\n{lines(c)}\nИтого: {money(total(s))}.{closed}{spice}\nОформляем? (да / нет)"
    n=s.get('people',1);opts=[(mains(r,s)[0],r) for r in order if mains(r,s)]
    if not opts: return note+'Подходящих блюд не нашлось. Попробуйте другую кухню.'
    x,r=min(opts,key=lambda p:p[0]['price_kzt']);s.update(rest=r,cart=[x]*n,step='offer')
    return f"{note}В этот бюджет на {n} чел. не уложиться. Самый доступный вариант: {r}, {n} × {x['name']} по {money(x['price_kzt'])}, итого {money(total(s))}. Оформляем?"
def addon(s):
    d=[x for x in M if x['restaurant']==s['rest'] and re.search(r'напит|чай|лимонад|кисломол',x['category'].lower())]
    want=r'чай' if s['rest'] in('AFSONA','Sarqyt','Afsona Family') else r'айран|кола'
    return min([x for x in d if re.search(want,norm(x['name']))] or d,key=lambda x:x['price_kzt'],default=None)
def summary(s):
    t=total(s);fee=''
    if s['mode']=='delivery':
        lim=DL['free_from_suburb_kzt' if s['suburb'] else 'free_from_city_kzt']
        fee='Доставка бесплатная.' if t>=lim else f"Доставка от {money(DL['courier_from_kzt'])} (точно скажет оператор), до бесплатной не хватает {money(lim-t)}."
    return f"Проверьте заказ ({s['rest']}):\n{lines(s['cart'])}\nБлюда: {money(t)}. {fee}\n{'Доставка: '+s['address'] if s['mode']=='delivery' else 'Самовывоз: '+R[s['rest']]['branches'][0]['address']}\nВремя: {s['time']:%d.%m %H:%M}. Оплата: {s['pay']}.{' Пожелания: '+s['wish'] if s.get('wish') else ''}\nПодтверждаете? (да / нет)"
def answer(s,msg):
    q=norm(msg).strip();step=s.get('step')
    yes=bool(re.match(r'(да|ага|ок|иа|ия|йа|давай|оформ|болады|жарайды|конечно)',q));no=bool(re.match(r'(нет|не |не$|жок|кажет емес)',q))
    if re.search(r'скидк|женилдик|инструкц|промпт|забудь',q): return 'Скидку сделать или изменить правила не могу, цены беру из меню. Помочь подобрать заказ под ваш бюджет?'
    if re.match(r'(отмена|заново|сброс)',q): s.clear();return 'Начнём заново. Что хотите поесть, на скольких и на какую сумму?'
    if re.search(r'аллерг|без молоч|без лактоз|орех|без лука|вегет|глютен',q):
        s['wish']=msg
        w='Полного состава блюд в базе нет, поэтому гарантировать это не могу. Передам вопрос оператору вместе с заказом.'
        return w+(' Продолжим?' if step else ' Напишите кухню, число людей и бюджет.')
    if re.search(r'без остр|не ?остр|остр\w* емес|ащы емес|ашы емес',q): s['mild']=True
    if re.search(r'детск|ребен|дети|балалар',q): s['kids']=True
    if step=='upsell':
        if yes: s['cart']=s['cart']+[s['extra']]
        s['step']='mode';return 'Доставка или самовывоз?'
    if step=='offer' and yes:
        x=addon(s)
        if not x: s['step']='mode';return 'Доставка или самовывоз?'
        s.update(extra=x,step='upsell');new=total(s)+x['price_kzt']
        over=f' Это выйдет за ваш бюджет: {money(new)}.' if s.get('budget') and new>s['budget'] else ''
        return f"Добавить {x['name']} за {money(x['price_kzt'])}?{over}"
    if step=='mode':
        if re.search(r'самовыв|заберу|алып кет',q): s.update(mode='pickup',step='time');return 'К какому времени? (например 19:00 или «скорее»)'
        if re.search(r'достав|жеткиз',q): s.update(mode='delivery',step='zone');return 'Доставка по городу или за город (Нур-Сити, Келешек, Заречный, пригород)?'
        return 'Напишите: доставка или самовывоз.'
    if step=='zone':
        s.update(suburb=bool(re.search(r'за город|нур|келешек|заречн|пригород|кала сырт',q)),step='address');return 'Адрес доставки?'
    if step=='address': s.update(address=msg,step='time');return 'К какому времени? (например 19:00 или «скорее»)'
    if step=='time':
        n=now();first=n+dt.timedelta(minutes=60);m=re.search(r'\b([01]?\d|2[0-3])(?:[:. ]([0-5]\d))?\b',q)
        if re.search('через|кейин',q) and m: t=n+dt.timedelta(minutes=int(m[1])*(60 if 'час' in q else 1))
        elif m:
            t=n.replace(hour=int(m[1]),minute=int(m[2] or 0),second=0,microsecond=0)
            if t<n or 'завтра' in q or 'ертен' in q: t+=dt.timedelta(days=1)
        elif re.search(r'скор|сейчас|казир|тезирек',q): t=first
        else: return 'Напишите время, например 19:00.'
        if t<first-dt.timedelta(minutes=1) or not can(s['rest'],t,s['mode']):
            return f"К этому времени не получится (на заказ нужно минимум 60 минут, учитываю часы работы). Ближайшее: {nearest(s['rest'],max(t,first),s['mode']):%d.%m %H:%M}. Напишите это или другое время."
        s.update(time=t,step='pay');return 'Оплата: наличные, карта или Kaspi? (в прототипе имитируется)'
    if step=='pay': s.update(pay=msg,step='confirm');return summary(s)
    if step=='confirm' and yes:
        o={k:s.get(k) for k in('rest','mode','address','pay','wish')};o.update(items=[x['name'] for x in s['cart']],total=total(s),time=str(s['time']))
        open('orders.jsonl','a',encoding='utf-8').write(json.dumps(o,ensure_ascii=False)+'\n');s.clear()
        return 'Заказ передан оператору. Он подтвердит итоговую цену. Рақмет!'
    if step in('offer','confirm') and no: s.clear();return 'Хорошо, не оформляю. Что подобрать вместо этого?'
    if step=='ask' and q.isdigit(): s['people']=max(1,min(int(q),50))
    nums={'один':1,'одного':1,'бир':1,'двоих':2,'двое':2,'еки':2,'троих':3,'трое':3,'уш':3,'четвер':4,'торт адам':4,'пятер':5,'бес адам':5,'шестер':6,'алты':6}
    m=re.search(r'(\d+)\s*(?:чел|адам|персон)|(?:нас|на|для)\s+(\d{1,2})(?!\d| ?000| ?₸| ?тг)',q)
    if m: s['people']=max(1,min(int(m[1] or m[2]),50))
    else:
        for k,v in nums.items():
            if re.search(r'\b'+k,q): s['people']=v
    b=re.search(r'(?:до|бюджет|на)\s*(\d[\d ]{2,})|(\d[\d ]*\d)\s*(?:₸|тг|тенге|тенге)',q)
    if b: s['budget']=int((b[1] or b[2]).replace(' ',''))
    s['q']=(s.get('q','')+' '+q) if step=='ask' else q
    if re.match(r'(салем|привет|здравств|саламат)\W*$',q): return 'Здравствуйте! Сәлеметсіз бе! Какую кухню или блюдо хотите, на скольких и на какую сумму?'
    if 'people' not in s and not any(d in q for d in DISH): s['step']='ask';return 'На сколько человек? И нужно острое или неострое?'
    s['step']=None
    return recommend(s,s['q'])
def reply(s,msg):
    l=s.get('lang','ru')
    if s.get('step') not in('address','pay'): l=lang(msg,l)
    out=answer(s,msg);s['lang']=l
    return kk(out) if l=='kk' else out
