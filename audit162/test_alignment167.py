"""Execute the aligned background implementation with realistic host rectangles.
The host layout, UIKit services and rendering remain explicit boundaries.
"""
import argparse,copy,json,struct
from pathlib import Path
from arm64 import CPU,require,release_version
from test_control_glass166 import Runtime as PreviousRuntime,NAV,SHELF,INSERTS,send
from test_home_glass165 import LABELS as HOME_LABELS
from test_feed_viewport import assemble_object, labels_for, sections, ROOT
EXTRA=['LFQH_FQHButton','LFQH_FQHReader','LFQH_FQHShelf','LFQH_FQHIconGlass','LFQH_FQHReaderCount','Lrecord_named','LRreader_panel']
class Runtime(PreviousRuntime):
    def __init__(self,data,slide=0,available=True):
        super().__init__(data,slide,available)
        self.parents[self.classes['SSReaderNavigationBarDownloadButton']]=self.classes['UIView']
        self._class('SSReaderNavigationBarBookShelfBtnInsertObject','NSObject')
        self._class('FQReaderSaaSBaseButton','UIButton')
        imp=0x33090000;self.hosts[imp]=('FQReaderSaaSBaseButton','layoutSubviews')
        self._add(self.classes['FQReaderSaaSBaseButton'],'layoutSubviews',imp,'v16@0:8')
        self.records=[];self.host_mutations=[];self.glass_state_writes=[];self.host_views=set();self.no_hit_api=False
    def responds(self,receiver,name):
        if name in ('btd_hitTestEdgeInsets','setBtd_hitTestEdgeInsets:'):
            return not self.no_hit_api and self.is_kind(receiver,self.classes['UIView'])
        return super().responds(receiver,name)
    def handle(self,cpu,pc):
        self.current_cpu=cpu
        if pc==self.slide+self.labels['Lrecord_named']:
            event=self.string(cpu.x[0])
            self.records.append((event,self.native(cpu.x[1])))
            return self.finish(cpu)
        r,sel=cpu.x[:2];name=self.selector_names.get(sel)
        if pc==self.CONFIG_SET and r in self.host_views and not self.is_kind(r,self.classes['UIImageView']): self.host_mutations.append(('configuration',r))
        if pc-self.slide==0xa5d4:
            if r in self.classes.values() and self.class_names[r]=='FQXGlassBackground167' and name in ('new','alloc'):
                value=self.view('FQXGlassBackground167','empty_native_glass')
                self.retain_balance[value]=1
                return self.finish(cpu,value)
            if r in self.objects:
                state=self.objects[r].state
                if name in ('setFrame:','setBounds:','setCenter:','setConfiguration:') and r in self.host_views and not self.is_kind(r,self.classes['UIImageView']):
                    self.host_mutations.append((name,r))
                if name in ('imageView','searchAndMoreView'): return self.finish(cpu,state.get(name,0))
                if name=='btd_hitTestEdgeInsets': return self.finish(cpu,fp=state.get('hitInsets',(0.,0.,0.,0.)))
                if name=='setBtd_hitTestEdgeInsets:':
                    state['hitInsets']=tuple(cpu.fp(i) for i in range(4));return self.finish(cpu)
                if name=='imageEdgeInsets': return self.finish(cpu,fp=state.get('imageEdgeInsets',(0.,0.,0.,0.)))
                if name=='setImageEdgeInsets:':
                    state['imageEdgeInsets']=tuple(cpu.fp(i) for i in range(4));return self.finish(cpu)
                if name in ('isSelected','isHighlighted'):
                    return self.finish(cpu,int(state.get(name[2:].lower(),False)))
                if name in ('setHighlighted:','setSelected:','setEnabled:'):
                    if self.class_names[self.objects[r].cls]=='FQXGlassBackground167':
                        self.glass_state_writes.append((r,name,bool(cpu.x[2])))
                    state[name[3].lower()+name[4:-1]]=bool(cpu.x[2]);return self.finish(cpu)
                if name in ('insertSubview:atIndex:','insertSubview:belowSubview:') and self.class_names[self.objects[cpu.x[2]].cls]=='FQXGlassBackground167':
                    child=cpu.x[2];cs=self.objects[child].state
                    require(cs['frame'][2:] in ((36.,36.),(34.,34.),(32.,32.),(28.,28.),(76.,32.),(54.,30.),(50.,30.),(88.,36.),(88.,34.)),
                            'Final native background bounds before insertion')
                    conf=self.objects[cs['configuration']].state
                    require(conf['style']=='glass' and not conf.get('image') and not conf.get('title'),'Glass configuration contains no copied host image/title')
                    require(self.transaction_stack[-1]['disableActions'],'Background publication is nonanimated')
                    self.reparent(child,r);state['subviews'].remove(child)
                    index=state['subviews'].index(cpu.x[3]) if name=='insertSubview:belowSubview:' else cpu.x[3]
                    state['subviews'].insert(index,child)
                    self.attachments.append(child)
                    return self.finish(cpu)
        return super().handle(cpu,pc)

def machine(data,labels,slide=0,available=True):
    r=Runtime(data,slide,available);r.labels=labels
    words=struct.unpack_from('<64I',data,0x800)
    c=CPU(data,r,slide,ranges=[(0x800,0x4000),(0x4878,0x48d0),(0x702c,0x7d00),(0x14080,0x800+words[61])])
    c.pointers.update(r.rebase_pointers);return c,r

def call(c,labels,name,*args): return c.run(labels[name],args=args,max_steps=1500000)
def icon(r,parent,name,frame,*,download=False,canvas=(0,0,24,24),image_size=(64,64)):
    cls='SSReaderNavigationBarDownloadButton' if download else 'FQReaderSaaSBaseButton' if name.startswith('shelf_') else 'UIButton'
    b=r.view(cls,name,frame,parent,clipsToBounds=False,opaque=True)
    image=r.obj('UIImage','PRIVATE_ORIGINAL_ASSET',size=image_size)
    iv=r.view('UIImageView',name+'_original_image',canvas,b)
    r.objects[iv].state.update(image=image,contentMode=1)
    r.objects[b].state.update(imageView=iv,images={0:image},titles={},attributedTitles={},configuration=0,
                              hitInsets=(0.,0.,0.,0.),imageEdgeInsets=(0.,0.,0.,0.),enabled=True,selected=False,highlighted=False,
                              userInteractionEnabled=True,control_targets=[(0x123456,r.sel('hostTap:'),64)])
    if download:
        r.objects[b].state['defaultIconView']=iv
        for child in ('completedIconView','progressArrowView','badgeLabel'):
            r.view('UIView',child,canvas,b)
    return b

def material(c,r,labels,b): return call(c,labels,'LFQH_FQHIconGlass',b)['result']
def hit_contains(r,v,rect):
    st=r.objects[v].state;x,y,w,h=st['bounds'];top,left,bottom,right=st.get('hitInsets',(0,0,0,0))
    a,b,c,d=rect
    return x+left<=a and y+top<=b and x+w-right>=a+c and y+h-bottom>=b+d

def layout_cost(runtime):
    boxes=sum(obj.name=='rect_snapshot' for obj in runtime.objects.values())
    transactions=sum(event['event']=='transaction_begin' for event in runtime.events)
    return boxes,transactions,len(runtime.glass_state_writes)

def predecessor_labels(data):
    # Recover the unchanged native component without recomposing newer
    # diagnostics and lifecycle code around the released 1.6.6 binary.
    code,strings=(ROOT/'native/ControlGlass.s').read_text().split('// @COMPONENT_DATA')
    obj=assemble_object('.text'+chr(10)+strings)
    section=next(s for s in sections(obj) if s['name']=='__text')
    require(section['reloc_count']==0,'Legacy string block has no relocations')
    literal=obj[section['offset']:section['offset']+section['size']].rstrip(bytes([0]))+bytes([0])
    require(data.count(literal)==1 and data.count(b'FQ165HOM')==1,
            'Released component and compatibility directory are unique')
    string_start=data.index(literal)
    component_start=0x800+struct.unpack_from('<I',data,data.index(b'FQ165HOM')+12)[0]
    words=struct.unpack_from('<64I',data,0x800)
    hook=struct.unpack_from('<28I',data,0x800+words[60]+16)[24]
    names=['LOldControlEnd','LFQH_FQHInstall','LFQH_FQHReader']
    source=chr(10).join([
        '.text','.set PATCH_BASE,0x800','Lpatch:',
        f'.space {component_start-0x800}',f'.set LHookOwned,Lpatch+{hook}',
        code,'.p2align 2','LOldControlEnd:',f'.org {string_start-0x800}',strings,
        '.p2align 2',*['.long '+name+' - Lpatch' for name in names]])+chr(10)
    obj=assemble_object(source)
    section=next(s for s in sections(obj) if s['name']=='__text')
    payload=obj[section['offset']:section['offset']+section['size']]
    offsets=struct.unpack_from('<3I',payload,len(payload)-12)
    component_end=0x800+offsets[0]
    require(section['reloc_count']==0 and
            data[component_start:component_end]==payload[component_start-0x800:component_end-0x800],
            'Negative control labels resolve against the exact released native code')
    return {name:0x800+offset for name,offset in zip(names,offsets)}


def exercise(data,labels,baseline):
    results=[]
    compact_reader=release_version(data) in ('1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0")
    nav_diameter=34. if compact_reader else 36.
    nav_padding=(nav_diameter-24.)*0.5
    refined_reader=release_version(data) in ('1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0")
    for slide in (0,0x100000000):
        c,r=machine(data,labels,slide)
        size_methods={cl:r.methods[r.get_method(r.classes[cl],r.sel('getInsertViewSize'))]['imp'] for cl in INSERTS}
        call(c,labels,'LFQH_FQHInstall')
        expected_hooks=10 if release_version(data) in ('1.7.3','1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0") else 7
        require(len([e for e in r.events if e['event']=='method_setImplementation'])==expected_hooks,'Exact stable hooks including scoped header owners')
        source=(ROOT/'native'/'AlignedGlass.m').read_text(encoding='utf-8')
        if release_version(data) in ('1.7.3','1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
            require('FQHHeader(Get(self,"searchBgView"))' in source and 'PrepareHeaderOwner' in source,'Header uses its clipped capsule path, not generic icon overflow')
        else:
            require('SSBookStoreCategorySignView' not in source and 'resetTopTabSearchViewWithRatio:' not in source and 'static void SearchColor(' not in source,'No category or interactive top-tab transition hook')
        for cl,imp in size_methods.items():require(r.methods[r.get_method(r.classes[cl],r.sel('getInsertViewSize'))]['imp']==imp,'Original insert dimensions remain authoritative')
        nav=r.view(NAV,'reader',(12,64,416,44),r.ROOT)
        back=icon(r,nav,'back',(12,10,24,24),canvas=(0,0,24,24))
        controls=[back];items=[]
        for i,cl in enumerate(INSERTS):
            b=icon(r,nav,cl,(180+i*48,10,24,24),download='Download' in cl,image_size=(96,96))
            controls.append(b);items.append(r.obj(cl,'insert',getInsertView=b,originalSize=(24.,24.)))
        text=r.label('shelf_text',nav,(60,10,90,24),'已加书架')
        r.objects[nav].state.update(backBtn=back,insertObjs=r.obj('NSArray','items',items=items+[r.obj('NSObject','unrelated',getInsertView=text)]))
        r.host_views.update([nav,text,*controls,*[v for b in controls for v in r.objects[b].state['subviews']]])
        before={v:copy.deepcopy(r.objects[v].state) for v in r.host_views}
        r.reenter_owner=nav
        send(c,r,nav,'layoutSubviews')
        require(r.reentered==1,'Configuration publication reenters the guarded reader callback')
        for b in controls:
            glass=material(c,r,labels,b);st=r.objects[glass].state
            require(st['frame']==((6.-nav_padding if b==back else -nav_padding),-nav_padding,nav_diameter,nav_diameter),
                    'Every background centered on original 24pt artwork, including custom download')
            require(hit_contains(r,b,st['frame']),'Native visible background is within the expanded original hit area')
            require(st['userInteractionEnabled']==0 and st['accessibilityElementsHidden'],'Background cannot steal events/accessibility')
        expected_back=(13.875,3.,18.,18.) if release_version(data) in ('1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0") else (9.,3.,18.,18.) if release_version(data)in ('1.78R10','1.78R11') else (15.,3.,18.,18.) if compact_reader else ((14.,2.,20.,20.) if refined_reader else (12.,0.,24.,24.))
        if release_version(data) in ('2.1.9', '2.2.0'):
            expected_back=(9.,3.,18.,18.)  # Centered default when no image provider is linked.
        require(r.objects[r.objects[back].state['imageView']].state['frame']==expected_back,
                '1.78 refines the back artwork to 20pt; older versions retain their 24pt optical contract')
        require(not r.host_mutations,'Production never sets host frame/bounds/center/configuration')
        refined_glyphs={r.objects[b].state['imageView'] for b in controls
                        if refined_reader and r.is_kind(b,r.classes['UIButton'])}
        for v in before:
            for field in ('frame','bounds','image','imageView','images','configuration','contentMode','text','font'):
                optical_geometry=field in ('frame','bounds') and v in refined_glyphs
                require(optical_geometry or (field=='frame' and v==r.objects[back].state['imageView']) or
                        r.objects[v].state.get(field)==before[v].get(field),'Host content and geometry unchanged: '+field)
        if refined_reader:
            for b in controls:
                glyph=r.objects[b].state['imageView']
                if glyph in refined_glyphs:
                    expected_glyph=(3.,3.,18.,18.) if compact_reader else (2.,2.,20.,20.)
                    require(r.objects[glyph].state['frame']==(expected_back if b==back else expected_glyph),
                            'Only the reviewed reader glyph rectangles change to the versioned optical size')
                require(hit_contains(r,b,((-4.,-10.,44.,44.) if b==back else (-10.,-10.,44.,44.))),
                        'Refined reader controls retain a 44pt minimum hit target')
        original_targets={b:before[b]['control_targets'] for b in controls}
        for b in controls:
            if r.is_kind(b,r.classes['UIControl']):
                rows=r.objects[b].state['control_targets'];require(all(row in rows for row in original_targets[b]) and len(rows)==3,'Passive observers preserve original touch actions')
                glass=material(c,r,labels,b)
                send(c,r,glass,'fqx167_down:',b);require(r.objects[glass].state['highlighted'],'Native press highlight')
                send(c,r,glass,'fqx167_up:',b);require(not r.objects[glass].state['highlighted'],'Native cancel/up highlight reset')
        # Settle the measured image rectangle once, then count actual calls from
        # ten equivalent layout callbacks on the same controls.
        r.uptime+=1.01
        send(c,r,nav,'layoutSubviews')
        settled_cost=layout_cost(r)
        for _ in range(10):
            send(c,r,nav,'layoutSubviews')
        require(layout_cost(r)==settled_cost,
                'Steady native icon layouts allocate no rect objects and perform no material state writes or transactions')
        back_state=r.objects[back].state
        back_glass=material(c,r,labels,back)
        back_state.update(enabled=False,selected=True,highlighted=True)
        send(c,r,nav,'layoutSubviews')
        require(r.glass_state_writes[-3:]==[(back_glass,'setEnabled:',False),
                (back_glass,'setSelected:',True),(back_glass,'setHighlighted:',True)],
                'A live host control state change still updates its native glass')
        back_state.update(enabled=True,selected=False,highlighted=False)
        send(c,r,nav,'layoutSubviews')
        # Safe-area/header movement belongs entirely to the host. Repeated
        # callbacks and nonzero parent origins cannot accumulate a plugin offset.
        for i in range(100):
            r.objects[nav].state['frame']=(12.,64.+(i%3)*12,416.,44.)
            r.uptime+=1.01
            send(c,r,nav,'layoutSubviews')
        require(not r.host_mutations and len(r.configurations)==5,'100 layouts reuse backgrounds without host/config mutations')
        glass=material(c,r,labels,back)
        # UIKit may animate its own pressed geometry. An unchanged host layout
        # must not overwrite that animation by treating the presentation as drift.
        r.objects[glass].state['frame']=(-5.,-5.,34.,34.)
        send(c,r,nav,'layoutSubviews')
        require(r.objects[glass].state['frame']==(-5.,-5.,34.,34.),'Unchanged layout does not reset UIKit press geometry')
        r.objects[glass].state['frame']=(-6.,-6.,36.,36.)
        call(c,labels,'LRreader_panel',nav)
        require(call(c,labels,'LFQH_FQHReaderCount',nav)['result']==5,'Legacy cleanup preserves the five owned backgrounds')
        require(len([e for e,_ in r.records if e=='controlLayout167'])>0,'Actual geometry recorded')
        encoded=json.dumps(r.records)
        require('PRIVATE_ORIGINAL_ASSET' not in encoded and '已加书架' not in encoded,'Geometry diagnostics omit content and images')
        for event,row in r.records:
            if event=='controlLayout167': require(set(row)=={'role','hostFrame','hostBounds','imageRect','glassRect','windowRect'},'Geometry-only event schema')
        r.objects[r.DEFAULTS].state['values']['FanqieAdBlock.GlassDisabled.1']=1
        send(c,r,nav,'layoutSubviews')
        for b in controls:
            require(not material(c,r,labels,b) and r.objects[b].state['hitInsets']==(0.,0.,0.,0.),'Disable removes owned glass and restores hit insets')
            require(r.objects[b].state['control_targets']==original_targets[b],'Disable removes only plugin observers')
        r.objects[r.DEFAULTS].state['values']['FanqieAdBlock.GlassDisabled.1']=0
        download=next(item for item in items if 'Download' in r.class_names[r.objects[item].cls])
        download_icon=r.objects[download].state['getInsertView']
        download_label=r.label('host_download_label',nav,(228,11,64,22),'查看下载')
        label_state=r.objects[download_label].state
        label_state.update(userInteractionEnabled=True,gestureRecognizers=[(download,r.sel('onDownloadBtnClick:'))])
        label_original=copy.deepcopy(label_state)
        r.host_views.add(download_label)
        r.reparent(download_icon,0)
        r.objects[download].state['getInsertView']=download_label
        send(c,r,nav,'layoutSubviews')
        glass=material(c,r,labels,download_label)
        siblings=r.objects[nav].state['subviews']
        require(glass and siblings[siblings.index(download_label)-1]==glass and not label_state['subviews'],
                'The native lens sits below the host download label, whose text is drawn in its own layer')
        require(r.objects[glass].state['frame']==(222.,6.,76.,32.) and hit_contains(r,download_label,(-6.,-5.,76.,32.)),
                'The pill covers the full 64pt label and remains inside its native gesture hit area')
        require(all(label_state[key]==label_original[key] for key in ('text','frame','gestureRecognizers','userInteractionEnabled')),
                'Text and host download tap target survive styling')
        require(any(event=='controlLayout167' and row['role']=='readerDownload' and row['glassRect']==[-6.,-5.,76.,32.]
                    for event,row in r.records),'Download geometry stays in label coordinates')
        r.reparent(download_label,0)
        r.reparent(download_icon,nav)
        r.objects[download].state['getInsertView']=download_icon
        send(c,r,nav,'layoutSubviews')
        require(glass not in siblings and not material(c,r,labels,download_label),
                'Switching back to the icon clears the old sibling glass')
        require(r.objects[material(c,r,labels,download_icon)].state['frame']==(-nav_padding,-nav_padding,nav_diameter,nav_diameter),
                'The native icon variant keeps its round material')
        for control, x in zip(controls[1:],(388,344,268,312)):
            r.objects[control].state['frame']=(x,10,24,24)
        shelf_label=r.label('reader_shelf_label',nav,(184,11,64,22),'加入书架')
        shelf_insert=r.obj('SSReaderNavigationBarBookShelfBtnInsertObject','bookshelf insert',getInsertView=shelf_label)
        shelf_state=r.objects[shelf_label].state
        shelf_target=(shelf_insert,r.sel('onBookShelfBtnClick:'))
        shelf_state.update(userInteractionEnabled=True,gestureRecognizers=[shelf_target])
        r.host_views.add(shelf_label)
        shelf_mutations=len(r.host_mutations)
        inserts=r.objects[r.objects[nav].state['insertObjs']].state['items']
        inserts.append(shelf_insert)
        send(c,r,nav,'layoutSubviews')
        shelf_glass=material(c,r,labels,shelf_label)
        require(shelf_glass and siblings[siblings.index(shelf_label)-1]==shelf_glass and
                r.objects[shelf_glass].state['frame']==(166.,22.-nav_diameter*0.5,88.,nav_diameter) and
                shelf_state['frame']==(178.,11.,64.,22.) and hit_contains(r,shelf_label,(-12.,11.-nav_diameter*0.5,88.,nav_diameter)),
                'Native label is centered with 12pt symmetric padding and the adjacent icon height')
        require(r.objects[download_icon].state['frame'][0]-nav_padding-(166+88)>=8.,
                'Widening left preserves at least 8pt to the right download lens')
        for text_value in ('已加书架','加入书架'):
            shelf_state['text']=r.text_object(text_value)
            send(c,r,nav,'layoutSubviews')
            require(material(c,r,labels,shelf_label)==shelf_glass and r.string_value(shelf_state['text'])==text_value and
                    shelf_state['frame']==(178.,11.,64.,22.) and shelf_state['gestureRecognizers']==[shelf_target] and
                    shelf_state['userInteractionEnabled'],
                    'Both native shelf states keep the same glass, live caption and original gesture')
        r.objects[text].state['frame']=(98,10,70,24)
        send(c,r,nav,'layoutSubviews')
        require(r.objects[shelf_glass].state['frame']==(176.,22.-nav_diameter*0.5,78.,nav_diameter) and shelf_state['frame']==(183.,11.,64.,22.),
                'A tighter native title reserves its 8pt gap while keeping the label centered')
        r.objects[text].state['frame']=(60,10,90,24)
        shelf_state['frame']=(184,11,64,22)
        for _ in range(10): send(c,r,nav,'layoutSubviews')
        require(shelf_state['frame']==(178.,11.,64.,22.),'Native relayout and repeated plugin callbacks cannot accumulate a shift')
        r.reparent(shelf_label,0)
        inserts.remove(shelf_insert)
        send(c,r,nav,'layoutSubviews')
        require(shelf_glass not in siblings and not material(c,r,labels,shelf_label) and shelf_state['frame']==(184.,11.,64.,22.),
                'Removing the host shelf insert restores its native frame and removes the sibling glass')
        require(all(mutation==('setFrame:',shelf_label) for mutation in r.host_mutations[shelf_mutations:]),
                'The targeted shelf caption is the only host view moved by this change')
        del r.host_mutations[shelf_mutations:]
        parent=r.view('UIView','shelf_header',(348,72,56,24),r.ROOT)
        search=icon(r,parent,'shelf_search',(0,0,24,24));more=icon(r,parent,'shelf_more',(32,0,24,24))
        vc=r.obj(SHELF,'shelf',searchButton=search,moreButton=more,searchAndMoreView=parent)
        r.host_views.update((parent,search,more))
        stable_shelf=release_version(data) in ('1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0")
        aligned_shelf=release_version(data) in ('1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0")
        custom_dock={'FanqieX.BottomLengthScale.1':0.7,'FanqieX.BottomButtonWidthScale.1':0.85}
        r.objects[r.DEFAULTS].state['values'].update(custom_dock)
        shelf_hit=(-16.,-4.,76.,32.) if stable_shelf else (-18.,-6.,80.,36.)
        for y in (72.,92.,64.,104.,72.):
            r.objects[parent].state['frame']=(348.,y,56.,24.)
            send(c,r,vc,'viewDidLayoutSubviews')
            require(r.objects[parent].state['frame']==(310. if aligned_shelf else 348.,y,56.,24.),
                    'Toolbar keeps the host vertical origin and aligns its trailing material to the 20pt grid')
            require(r.objects[search].state['frame']==(0,0,24,24) and r.objects[more].state['frame']==(32,0,24,24),'Shelf buttons retain host-local frames')
            require(hit_contains(r,parent,shelf_hit),'Container also admits touches on both visible outer rims')
        a=r.objects[material(c,r,labels,search)].state['frame'];z=r.objects[material(c,r,labels,more)].state['frame']
        require(32+z[0]-(a[0]+a[2])==(12 if stable_shelf else 8),'Device-reported host centers retain spacing between the glass circles')
        require(all(m==('setFrame:',parent) for m in r.host_mutations) if aligned_shelf else not r.host_mutations,
                'Only the shelf holder moves to align the page grid; its native buttons and targets are preserved')
        search_frame=(-10.,2.,20.,20.) if stable_shelf else (-12.,0.,24.,24.)
        more_frame=(-4.5,2.,20.,20.) if aligned_shelf else (2.,2.,20.,20.) if stable_shelf else (0.,0.,24.,24.)
        require(r.objects[r.objects[search].state['imageView']].state['frame']==search_frame,'Search artwork keeps balanced padding')
        require(r.objects[r.objects[more].state['imageView']].state['frame']==more_frame,'More uses the release-specific native artwork alignment')
        if aligned_shelf:
            # Alpha bounds from the actual bookshelf_more @2x and @3x PNGs.
            for center,canvas in ((39.5,48.),(59.5,72.)):
                require(abs(more_frame[0]+more_frame[2]*center/canvas-12)<0.05,
                        'Both actual resource alpha centers lie at the glass center within 0.05pt')
            require(all(r.objects[r.DEFAULTS].state['values'][k]==v for k,v in custom_dock.items()),
                    'The shelf page grid never rewrites custom bottom dimensions')
        for button,expected in ((search,search_frame),(more,more_frame)):
            iv=r.objects[button].state['imageView']
            for _ in range(10):
                r.objects[iv].state['frame']=(0.,0.,24.,24.)
                send(c,r,button,'layoutSubviews')
                require(r.objects[iv].state['frame']==expected,'Button layout reapplies optical alignment after host resets artwork')
        # A deliberately off-center original image still determines the lens
        # center without altering its host or its image view.
        r.objects[search].state['bounds']=(5.,7.,24.,24.)
        iv=r.objects[search].state['imageView'];r.objects[iv].state['frame']=(7.,10.,18.,16.);r.objects[iv].state['bounds']=(0.,0.,18.,16.)
        send(c,r,vc,'viewDidLayoutSubviews')
        glass=material(c,r,labels,search)
        require(r.objects[glass].state['frame']==((-11.,3.,32.,32.) if stable_shelf else (-13.,1.,36.,36.)),'Nonzero bounds and asymmetric image rectangles stay centered')
        replacement=r.view('UIImageView','host_recreated_image',(9.,9.,16.,20.),search)
        r.objects[search].state['imageView']=replacement
        send(c,r,vc,'viewDidLayoutSubviews')
        require(r.objects[glass].state['frame']==((-11.,3.,32.,32.) if stable_shelf else (-13.,1.,36.,36.)),'Host-recreated image drives the new center without a stale image reference')
        if aligned_shelf:
            r.objects[more].state['hidden']=True
            r.objects[vc].state['moreButton']=0
            send(c,r,vc,'viewDidLayoutSubviews')
            x=r.objects[parent].state['frame'][0]
            search_glass=r.objects[glass].state['frame']
            require(x+search_glass[0]+search_glass[2]-5==370.,
                    'A search-only toolbar aligns its visible trailing circle with the same page grid')
            r.objects[vc].state['moreButton']=more
            r.objects[more].state['hidden']=False
            send(c,r,vc,'viewDidLayoutSubviews')
        r.objects[r.DEFAULTS].state['values']['FanqieAdBlock.GlassDisabled.1']=1
        send(c,r,vc,'viewDidLayoutSubviews')
        require(r.objects[parent].state['hitInsets']==(0.,0.,0.,0.),'Shelf container hit expansion is restored on disable')
        if aligned_shelf:
            require(r.objects[parent].state['frame']==(348.,72.,56.,24.),'Disabling restores the last native holder frame')
        require(not material(c,r,labels,search) and not material(c,r,labels,more),'Shelf backgrounds removed on disable')
        require(r.objects[search].state['imageView']==replacement and r.objects[replacement].state['frame']==(9.,9.,16.,20.),'Disable preserves the latest host-created artwork and layout')
        results.append('host frame/content preservation; download icon/text and both shelf action states; nonzero origins; 100 layouts; ten settled layouts with zero new rects, material state writes or transactions; state changes; hit areas; restoration; slide '+hex(slide))
    # Execute the actual 1.6.6 predecessor as a negative control: its 36pt
    # wrapper leaves a host's 24pt child drawing at the old top-left origin.
    old_labels=predecessor_labels(baseline)
    c,r=machine(baseline,{**old_labels,'Lrecord_named':-1})
    call(c,old_labels,'LFQH_FQHInstall')
    nav=r.view(NAV,'old_nav',(0,64,440,44),r.ROOT)
    back=icon(r,nav,'old_back',(16,10,24,24))
    r.objects[nav].state.update(backBtn=back,insertObjs=r.obj('NSArray','empty',items=[]))
    r.host_views.add(back)
    send(c,r,nav,'layoutSubviews')
    require(r.host_mutations and r.objects[back].state['frame'][2:]==(36.,36.),'1.6.6 changes original button geometry/configuration')
    iv=r.objects[back].state['imageView'];require(r.objects[iv].state['frame']==(0,0,24,24),'Original host drawing still uses 24pt canvas')
    require(r.objects[back].state['bounds'][2]/2 != r.objects[iv].state['frame'][2]/2,'Negative control reproduces the icon/background center mismatch')
    results.append('actual 1.6.6 negative control: native configuration/geometry mutate host while custom 24pt drawing stays anchored')
    for available in (False,True):
        c,r=machine(data,labels,available=available)
        if available:r.nil_button_factory=True
        b=icon(r,r.ROOT,'unavailable',(0,0,24,24));before=copy.deepcopy(r.objects[b].state);r.host_views.add(b)
        call(c,labels,'LFQH_FQHButton',b)
        require(r.objects[b].state==before and not r.host_mutations,'Unavailable or nil factory leaves original controls untouched')
    results.append('missing API and nil factory')
    return results
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    data=a.candidate.read_bytes();labels=labels_for(data,a.candidate.with_suffix('.composed.s'),HOME_LABELS+EXTRA)
    report={'passed':True,'device_tested':False,'cases':exercise(data,labels,a.baseline.read_bytes()),'limits':['UIKit layout/graphics boundaries are explicit models. No screenshot pixel acceptance or actual iOS touch routing.']}
    a.report.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
