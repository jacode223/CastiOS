/* Experimental UHCI full-speed root-port MSC, polled DMA with bounded waits.
 * Reference: Intel UHCI design guide / OSDev UHCI. Boot HID root ports; no hubs. */
struct lhid {struct usbdev dev;struct hid_boot_keys keys;struct hid_boot_mouse mouse;
 u8 kind,toggle,valid,interval;};
static struct {u32 bdf,frames,tds,buf,hid;u16 io;u8 dead,low,hid_count;struct lhid input[2];} L;
static void uhci_hid_release(struct lhid*h){
 if(h->kind==1){const u8 release[8]={0};hid_boot_report(&h->keys,release,X.key_emit);}
 else {*X.mouse_buttons=0;*X.usb_mouse_ready=0;*X.mouse_event=1;}
 h->valid=0;
}
static u16 lin(u32 o){u16 v;__asm__ volatile("inw %w1,%0":"=a"(v):"d"((u16)(L.io+o)));return v;}
static void lout(u32 o,u16 v){__asm__ volatile("outw %0,%w1"::"a"(v),"d"((u16)(L.io+o)));}
static int lwait(u32 o,u16 mask,u16 val,u32 ticks){
 u32 start=*X.ticks;for(u32 n=0;n<30000000;n++){
  if((lin(o)&mask)==val)return 1;
  if((u32)(*X.ticks-start)>=ticks)break;
  usb_wait_step(n);
 }return 0;
}
static int uhci_stop(void){
 if(!L.io)return 1;
 if(pcird(L.bdf,0)==0xffffffffU)return 0;
 lout(0,0);if(!lwait(2,32,32,100))return 0;L.io=0;
 for(u32 i=0;i<L.hid_count;i++)uhci_hid_release(&L.input[i]);
 L.hid_count=0;
 if(L.hid)X.free(L.hid);
 L.hid=0;
 if(L.frames)X.free(L.frames);
 if(L.tds)X.free(L.tds);
 if(L.buf)X.free(L.buf);
 L.frames=L.tds=L.buf=0;return 1;
}
static int lconnected(struct usbdev*d){return L.io&&!L.dead&&(lin(16+d->port*2)&7)==5;}
/* DMA frame schedule is stopped before touching descriptors or buffer again. */
static int lpacket(u32 addr,u32 ep,u32 mps,u32 pid,void*data,u32 n,u8*toggle){
 if(!L.io||L.dead||!mps||mps>64||n>3072)return -1;
 u32 cnt=n?(n+mps-1)/mps:1;if(cnt>255)return -1;
 lout(0,0);if(!lwait(2,32,32,100)){L.dead=1;return -1;}
 volatile u32*qh=(volatile u32*)L.tds;volatile u32*td=qh+4;
 if(pid!=0x69&&n)memcopy((void*)L.buf,data,n);
 for(u32 i=0,off=0;i<cnt;i++){
  u32 take=n-off;if(take>mps)take=mps;
  volatile u32*t=td+4*i;t[0]=(i+1==cnt)?1:(L.tds+16*(i+2))|4;
  t[1]=(3<<27)|(1<<23)|((u32)L.low<<26)|(pid==0x69?1<<29:0)|0x7ff;
  t[2]=pid|(addr<<8)|(ep<<15)|(((*toggle^(i&1))&1)<<19)|(((take-1)&2047)<<21);
  t[3]=L.buf+off;off+=take;
 }
 qh[0]=1;qh[1]=L.tds+16;barrier();lout(2,0x3f);lout(0,0xc1);
 u32 actual=0,completed=0,start=*X.ticks;int ok=0;
 for(u32 spin=0;spin<30000000;spin++){
  while(completed<cnt){u32 st=td[completed*4+1];if(st&(1<<23))break;
   if(st&0x7e0000)goto done;
   u32 got=(st+1)&2047,take=n-actual;if(take>mps)take=mps;
   if(got>take)goto done;
   actual+=got;completed++;
   if(got<take||completed==cnt){ok=1;goto done;}
  }
  if((u32)(*X.ticks-start)>=200)break;
  usb_wait_step(spin);
 }
 done:lout(0,0);if(!lwait(2,32,32,100)){L.dead=1;return -1;}
 if(L.hid_count)lout(0,0xc1);
 if(!ok)return -1;
 if(pid==0x69&&actual)memcopy(data,(void*)L.buf,actual);
 *toggle^=completed&1;return actual;
}
static int lcontrol(struct usbdev*d,u8 type,u8 req,u16 val,u16 idx,void*data,u16 n){
 L.low=d->low;
 u8 s[8]={type,req,val,val>>8,idx,idx>>8,n,n>>8},t=0;
 if(lpacket(d->address,0,d->mps0,0x2d,s,8,&t)!=8)return -1;
 t=1;int got=0;
 if(n){got=lpacket(d->address,0,d->mps0,(type&128)?0x69:0xe1,data,n,&t);if(got<0)return -1;}
 t=1;if(lpacket(d->address,0,d->mps0,(n&&(type&128))?0xe1:0x69,0,0,&t)<0)return -1;
 return got;
}
static int lbulk(struct usbdev*d,int in,void*data,u32 n){
 L.low=0;
 return lpacket(d->address,in?d->epin:d->epout,in?d->mpsin:d->mpsout,in?0x69:0xe1,data,n,in?&d->tin:&d->tout);
}
static int uhci_start(u32 bdf){
 u32 bar=pcird(bdf,0x20);if(!(bar&1)||(bar&~31U)>0xffe0||!(bar&~31U))return 0;
 L.bdf=bdf;L.io=bar&~31U;L.dead=1;
 u32 a=(bdf<<8)|0x80000004;u16 v;
 __asm__ volatile("outl %0,%w1"::"a"(a),"d"((u16)0xcf8));
 __asm__ volatile("inw %w1,%0":"=a"(v):"d"((u16)0xcfc));v|=5;
 __asm__ volatile("outw %0,%w1"::"a"(v),"d"((u16)0xcfc));
 pciwr(bdf,0xc0,0x8f00);lout(4,0);lout(0,0);
 if(!lwait(2,32,32,100))return 0;
 lout(0,2);if(!lwait(0,2,0,100))return 0;
 if(!L.frames)L.frames=X.alloc();
 if(!L.tds)L.tds=X.alloc();
 if(!L.buf)L.buf=X.alloc();
 if(!L.frames||!L.tds||!L.buf)return 0;
 u32*f=(u32*)L.frames;for(u32 i=0;i<1024;i++)f[i]=L.tds|2;
 ((u32*)L.tds)[0]=((u32*)L.tds)[1]=1;
 __asm__ volatile("outl %0,%w1"::"a"(L.frames),"d"((u16)(L.io+8)));
 __asm__ volatile("outb %0,%w1"::"a"((u8)64),"d"((u16)(L.io+12)));
 lout(6,0);lout(2,0x3f);lout(0,0xc1);L.dead=0;return 1;
}

/* Interrupt transfers stay queued across NAKs. The controller owns active TDs;
 * completed descriptors are rearmed before publishing their QH element. */
static void lhid_arm(u32 i){
 struct lhid*h=&L.input[i];u32 base=L.hid+i*128;volatile u32*t=(volatile u32*)(base+16);
 u32 n=h->kind==1?8:3;
 t[0]=1;t[1]=(3U<<27)|((u32)h->dev.low<<26)|(1U<<23)|0x7ff;
 t[2]=0x69|((u32)h->dev.address<<8)|((u32)h->dev.epin<<15)|((u32)h->toggle<<19)|((n-1)<<21);
 t[3]=base+64;barrier();((volatile u32*)base)[1]=base+16;
}
static void uhci_hid_start(void){
 if(!L.hid_count)return;
 L.hid=X.alloc();if(!L.hid){
  for(u32 i=0;i<L.hid_count;i++)uhci_hid_release(&L.input[i]);
  L.hid_count=0;return;
 }
 lout(0,0);if(!lwait(2,32,32,100)){L.dead=1;return;}
 u32 period=1;
 for(u32 i=0;i<L.hid_count;i++){
  while(period<L.input[i].interval)period*=2;
  ((u32*)(L.hid+i*128))[0]=i+1<L.hid_count?(L.hid+(i+1)*128)|2:L.tds|2;
  lhid_arm(i);
 }
 for(u32 f=0;f<1024;f++)((u32*)L.frames)[f]=((f%period)?L.tds:L.hid)|2;
 barrier();lout(0,0xc1);
}
static void uhci_hid_poll(void){
 if(!L.io||L.dead||!L.hid)return;
 for(u32 i=0;i<L.hid_count;i++){
  struct lhid*h=&L.input[i];if(!h->valid)continue;
  volatile u32*t=(volatile u32*)(L.hid+i*128+16);u32 st=t[1];
  if(!(lin(16+2*h->dev.port)&1)){
   ((volatile u32*)(L.hid+i*128))[1]=1;uhci_hid_release(h);continue;
  }
  if(st&(1U<<23))continue;
  if(st&0x760000){uhci_hid_release(h);continue;}
  u32 n=(st+1)&2047;const u8*b=(const u8*)(L.hid+i*128+64);
  if(h->kind==1){if(n==8)hid_boot_report(&h->keys,b,X.key_emit);}
  else if(n==3)hid_boot_mouse_report(&h->mouse,b,n,hid_mouse_emit);
  h->toggle^=1;lhid_arm(i);
 }
}
static int uhci_hid_config(struct usbdev*d,const u8*b,u32 size){
 u8 kind=0,iface=0;u32 before=L.hid_count;
 for(u32 o=0;o+2<=size;){
  u32 n=b[o];if(n<2||n>size-o)return 0;
  if(b[o+1]==4){kind=0;if(n>=9&&!b[o+3]&&b[o+5]==3&&b[o+6]==1&&(b[o+7]==1||b[o+7]==2)){kind=b[o+7];iface=b[o+2];}}
  if(kind&&b[o+1]==5&&n>=7&&(b[o+2]&128)&&(b[o+2]&15)&&(b[o+3]&3)==3&&b[o+6]&&L.hid_count<2){
   u32 m=le16(b+o+4);if(m<(kind==1?8U:3U)||m>(d->low?8U:64U))return 0;
   if(L.hid_count==before&&lcontrol(d,0,9,d->cfg,0,0,0)<0)return 0;
   if(lcontrol(d,0x21,11,0,iface,0,0)<0)return 0;
   lcontrol(d,0x21,10,0,iface,0,0);
   struct lhid*h=&L.input[L.hid_count++];zero(h,sizeof *h);h->dev=*d;h->dev.epin=b[o+2]&15;
   h->kind=kind;h->valid=1;h->interval=b[o+6];
   if(kind==2)*X.usb_mouse_ready=1;
   kind=0;
  }
  o+=n;
 }
 return L.hid_count>before;
}
