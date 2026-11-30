





























































#include <Pixy2.h>
#include <PIDLoop.h>
#include "FuzzyController.h"
#include "FuzzyControllerV2.h"
#include "FuzzyControllerV3.h"
#include "TrackingHarness.h"


#define TARGET_SIGMAP   CCC_SIG3   
#define MAX_BLOCKS      1          
#define PAN_PGAIN       400        
#define TILT_PGAIN      500
#define PAN_RATIO       0.8f       
#define CSV_EVERY       1          
#define FPS_PERIOD_MS   2000UL     

#define RAMP_BOUND      85.0f      
#define RAMP_WARM       15         
#define STEP_BIAS_MAX   100        









class TunablePid
{
public:
  TunablePid(int32_t pgain, int32_t igain, int32_t dgain, bool servo)
  {
    m_pgain = pgain;
    m_igain = igain;
    m_dgain = dgain;
    m_servo = servo;
    m_frac  = false;
    m_acc   = 0;
    reset();
  }

  void setGains(int32_t p, int32_t i, int32_t d)
  {
    m_pgain = p;
    m_igain = i;
    m_dgain = d;
  }

  
  
  
  void setFrac(bool f)
  {
    m_frac = f;
    m_acc  = 0;
  }

  void reset()
  {
    m_command   = m_servo ? PIXY_RCS_CENTER_POS : 0;
    m_integral  = 0;
    m_prevError = 0x80000000L;
    m_acc       = 0;
  }

  void update(int32_t error)
  {
    if (m_prevError != 0x80000000L)
    {
      m_integral += error;
      if (m_integral >  2000) m_integral =  2000;   
      else if (m_integral < -2000) m_integral = -2000;

      int32_t num = error * m_pgain
                    + ((m_integral * m_igain) >> 4)
                    + (error - m_prevError) * m_dgain;
      int32_t pid;
      if (m_frac)
      {
        
        
        int32_t v = num + m_acc;
        pid = v >> 10;
        m_acc = v - (pid << 10);
      }
      else
      {
        pid = num >> 10;
      }

      if (m_servo)
      {
        m_command += pid;
        if (m_command > PIXY_RCS_MAX_POS)      m_command = PIXY_RCS_MAX_POS;
        else if (m_command < PIXY_RCS_MIN_POS) m_command = PIXY_RCS_MIN_POS;
      }
      else
      {
        m_command = pid;
      }
    }
    m_prevError = error;
  }

  int32_t m_command;

private:
  int32_t m_pgain;
  int32_t m_igain;
  int32_t m_dgain;
  int32_t m_prevError;
  int32_t m_integral;
  bool    m_servo;
  bool    m_frac;
  int32_t m_acc;
};


struct ICtrl
{
  virtual void    reset()           = 0;
  virtual void    update(int32_t e) = 0;
  virtual int32_t cmd()             = 0;
  
  
  
  virtual void    setCmd(int32_t c) = 0;
};

struct PidCtrl : ICtrl
{
  TunablePid loop;
  PidCtrl(int32_t p, int32_t d) : loop(p, 0, d, true) {}
  void    reset()           { loop.reset(); }
  void    update(int32_t e) { loop.update(e); }
  int32_t cmd()             { return loop.m_command; }
  void    setCmd(int32_t c) { loop.m_command = c; }
  void    setGains(int32_t p, int32_t i, int32_t d) { loop.setGains(p, i, d); }
  void    setFrac(bool f)   { loop.setFrac(f); }
};

struct Flc1Ctrl : ICtrl
{
  FuzzyController loop;
  Flc1Ctrl() : loop(true) {}
  void    reset()           { loop.reset(); }
  void    update(int32_t e) { loop.update(e); }
  int32_t cmd()             { return loop.m_command; }
  void    setCmd(int32_t c) { loop.m_command = c; }
};

struct Flc2Ctrl : ICtrl
{
  FuzzyControllerV2 loop;
  Flc2Ctrl(float eMax, float dMax) : loop(eMax, dMax, true) {}
  void    reset()               { loop.reset(); }
  void    update(int32_t e)     { loop.update(e); }
  int32_t cmd()                 { return loop.m_command; }
  void    setCmd(int32_t c)     { loop.m_command = c; }
  void    configure(float eMax, float dMax) { loop.configure(eMax, dMax); }
  void    setK1(float k1)       { loop.setK1(k1); }
  void    setD(float d)         { loop.setD(d); }
  void    setK2Scale(float s)   { loop.setK2DefaultScale(s); }
};

struct Flc3Ctrl : ICtrl
{
  FuzzyControllerV3 loop;
  Flc3Ctrl(float eMax, float dMax) : loop(eMax, dMax, true) {}
  void    reset()               { loop.reset(); }
  void    update(int32_t e)     { loop.update(e); }
  int32_t cmd()                 { return loop.m_command; }
  void    setCmd(int32_t c)     { loop.m_command = c; }
  void    configure(float eMax, float dMax) { loop.configure(eMax, dMax); }
  void    setK1(float k1)       { loop.setK1(k1); }
  void    setD(float d)         { loop.setD(d); }
  void    setK2Scale(float s)   { loop.setK2Scale(s); }
  void    setKi(float ki)       { loop.setKi(ki); }
  void    setDa(float da)       { loop.setDa(da); }
};


Pixy2 pixy;

PidCtrl  panPid (PAN_PGAIN,  PAN_PGAIN);
PidCtrl  tiltPid(TILT_PGAIN, TILT_PGAIN);

Flc1Ctrl panF1;
Flc1Ctrl tiltF1;

Flc2Ctrl panF2 (158.0f, 20.0f);   
Flc2Ctrl tiltF2(104.0f, 20.0f);   

Flc3Ctrl panF3 (158.0f, 20.0f);
Flc3Ctrl tiltF3(104.0f, 20.0f);

ICtrl  *cPan  = &panPid;
ICtrl  *cTilt = &tiltPid;
uint8_t mode  = 1;
const char *modeName = "PID";

AxisHarness hPan;
AxisHarness hTilt;

int32_t bias     = 0;        
int32_t stepPx   = 20;       
int8_t  biasAxis = 1;        


int32_t tunePidP = TILT_PGAIN;
int32_t tunePidD = TILT_PGAIN;



int32_t tunePidI = 64;



float tuneK1 = 0.488f;
float tuneD  = 0.488f;
float tuneK2 = 1.0f;      
float tuneKi = 0.0f;      
float tuneDa = 1.0f;      








float tuneDMax = 20.0f;
float eMaxPan  = 158.0f;  
float eMaxTilt = 104.0f;


float    rampRate   = 20.0f;   
bool     rampOn     = false;
int8_t   rampDir    = 0;       
float    rampPos    = 0.0f;    
uint32_t rampLastMs = 0;
uint8_t  rampWarm   = 0;       
bool     rampMoveArmed = false;

bool    csvOn   = true;
uint8_t csvCnt  = 0;

int32_t prevPanE  = 0;
int32_t prevTiltE = 0;
bool    havePrev  = false;

float    loopHz     = 0.0f;
uint32_t lastLoopUs = 0;
uint32_t lastFpsMs  = 0;
int32_t  pixyFps    = 0;


uint32_t blockErrs  = 0;
uint32_t lastErrMs  = 0;
uint32_t lastSeenMs = 0;
uint32_t lastWarnMs = 0;




#define LOST_PARK_FRAMES 30   
uint32_t lostFrames  = 0;
uint8_t  lostRun     = 0;
uint8_t  lostRunMax  = 0;
bool     parked      = false;
int32_t  holdPanCmd  = PIXY_RCS_CENTER_POS;
int32_t  holdTiltCmd = PIXY_RCS_CENTER_POS;


#ifdef __AVR__
extern uint8_t __heap_start;
extern void   *__brkval;
static int freeMemory()
{
  int v;
  return (int)&v - (__brkval ? (int)__brkval : (int)&__heap_start);
}
#else
static int freeMemory() { return -1; }
#endif

static const char *axisName() { return biasAxis ? "tilt" : "pan"; }





static int32_t probeDelta(ICtrl *c, int32_t e)
{
  
  
  
  c->reset();
  c->update(e);
  int32_t before = c->cmd();
  c->update(e);
  return c->cmd() - before;
}



static void pidCloneCheck()
{
  struct { int32_t p, d; } g[3] = { { 500, 500 }, { 250, 900 }, { 650, 300 } };
  static const int32_t seq[10] = { 40, 25, 8, 0, -5, -1, 0, 12, -30, 0 };

  uint16_t n = 0, bad = 0;
  for (uint8_t k = 0; k < 3; k++)
  {
    PIDLoop    ref(g[k].p, 0, g[k].d, true);
    TunablePid mine(g[k].p, 0, g[k].d, true);
    for (uint8_t i = 0; i < 10; i++)
    {
      ref.update(seq[i]);
      mine.update(seq[i]);
      n++;
      if (ref.m_command != mine.m_command) bad++;
    }
  }

  Serial.print(F("# pidchk: "));
  Serial.print(n);
  Serial.print(F(" samples, "));
  Serial.print(bad);
  Serial.println(bad ? F(" mismatches -- TunablePid is NOT PIDLoop")
                     : F(" mismatches: identical to PIDLoop"));
}

void selfTest()
{
  struct { const char *name; ICtrl *c; } cs[4] = {
    { "PID",    &panPid },
    { "FLC v1", &panF1  },
    { "FLC v2", &panF2  },
    { "FLC v3", &panF3  },
  };

  int32_t refPos = probeDelta(&panPid, 50);
  bool ok = (refPos > 0);

  Serial.print(F("# selftest e=+50 -> dcmd:"));
  for (uint8_t i = 0; i < 4; i++)
  {
    int32_t d = probeDelta(cs[i].c, 50);
    Serial.print(' ');
    Serial.print(cs[i].name);
    Serial.print('=');
    if (d > 0) Serial.print('+');
    Serial.print(d);
    if ((d > 0) != (refPos > 0)) ok = false;
  }
  Serial.println();

  for (uint8_t i = 0; i < 4; i++) cs[i].c->reset();

  if (ok)
    Serial.println(F("# selftest PASS"));
  else
    Serial.println(F("# selftest FAIL: a controller drives the servo the WRONG WAY"));
}

void printHelp()
{
  Serial.println(F("# keys:"));
  Serial.println(F("#   1-6 mode: PID | FLC v1 | FLC v2 | FLC v3 | PID+I | PID+frac"));
  Serial.println(F("#   +/- step the active axis | b step size | x axis (tilt/pan)"));
  Serial.println(F("#   0 clear bias+ramp | r reset | p summary | s csv header | c csv"));
  Serial.println(F("#   g/v PID P/D | I PID I | k/j FLC K1/D | i v3 Ki | f v3 de filter"));
  Serial.println(F("#   y        cycle FLC derivative range 20/8/4/2 px/frame"));
  Serial.println(F("#   w step window | R ramp | T ramp rate | m/M move | d diag | h help"));
}

void printCsvHeader()
{
  Serial.println(F("t_ms,mode,n,pan_e,pan_ectl,pan_de,tilt_e,tilt_ectl,tilt_de,"
                   "pan_cmd,tilt_cmd,pan_du,tilt_du,lost,bias,axis"));
}

void printCsv(uint32_t t,
              int32_t pe, int32_t pec, int32_t pde,
              int32_t te, int32_t tec, int32_t tde,
              int32_t pcmd, int32_t tcmd,
              uint32_t pdu, uint32_t tdu)
{
  Serial.print(t);        Serial.print(',');
  Serial.print(mode);     Serial.print(',');
  Serial.print(pixy.ccc.numBlocks); Serial.print(',');
  Serial.print(pe);       Serial.print(',');
  Serial.print(pec);      Serial.print(',');
  Serial.print(pde);      Serial.print(',');
  Serial.print(te);       Serial.print(',');
  Serial.print(tec);      Serial.print(',');
  Serial.print(tde);      Serial.print(',');
  Serial.print(pcmd);     Serial.print(',');
  Serial.print(tcmd);     Serial.print(',');
  Serial.print(pdu);      Serial.print(',');
  Serial.print(tdu);      Serial.print(',');
  Serial.print(lostFrames); Serial.print(',');
  Serial.print(bias);     Serial.print(',');
  Serial.println(biasAxis);
}

void printAxis(const char *name, const AxisHarness &h)
{
  Serial.print(F("# "));
  Serial.print(name);                    Serial.print(',');
  Serial.print(h.frames());              Serial.print(',');
  Serial.print(h.windowMeanAbs(), 2);    Serial.print(',');
  Serial.print(h.windowRms(), 2);        Serial.print(',');
  Serial.print(h.maxAbs());              Serial.print(',');
  Serial.print(h.stallPercent(), 1);     Serial.print(',');
  Serial.print(h.cmdMin());              Serial.print(',');
  Serial.print(h.cmdMax());              Serial.print(',');
  Serial.print(h.duMin());               Serial.print(',');
  Serial.print(h.duAvg(), 1);            Serial.print(',');
  Serial.println(h.duMax());
}

void printStep(const char *name, const AxisHarness &h)
{
  const StepTrace &s = h.step();
  if (s.step == 0) return;

  Serial.print(F("# STEP "));
  Serial.print(name);
  Serial.print(F(": size="));
  Serial.print(s.step);
  Serial.print(F("px settled="));
  Serial.print(s.settleMs >= 0 ? F("YES") : F("NO"));
  if (s.settleMs >= 0)
  {
    Serial.print(F(" @"));
    Serial.print(s.settleMs);
    Serial.print(F("ms"));
  }
  Serial.print(F(" overshoot="));
  Serial.print(s.crossed ? -s.minNorm : 0);
  Serial.print(F("px rise="));
  Serial.print(s.riseDone ? s.riseMs : 0);
  Serial.print(F("ms ssErr="));
  Serial.print(h.windowMeanAbs(), 1);
  Serial.println(F("px"));
}

void printMove(const char *name, const AxisHarness &h)
{
  if (!h.moveFrames()) return;
  Serial.print(F("# MOVE "));
  Serial.print(name);
  Serial.print(F(": frames="));
  Serial.print(h.moveFrames());
  Serial.print(F(" meanLag="));
  Serial.print(h.moveMeanAbs(), 1);
  Serial.print(F("px maxLag="));
  Serial.print(h.moveMax());
  Serial.println(F("px"));
}

void printSummary()
{
  Serial.print(F("# ==== SUMMARY mode="));
  Serial.print(mode);
  Serial.print(' ');
  Serial.println(modeName);

  Serial.print(F("# bias_tilt="));
  Serial.print(biasAxis ? bias : 0);
  Serial.print(F(" px bias_pan="));
  Serial.print(biasAxis ? 0 : bias);
  Serial.print(F(" px bias_axis="));
  Serial.print(axisName());
  Serial.print(F(" step_size="));
  Serial.print(stepPx);
  Serial.print(F(" px window="));
  Serial.print(SS_WINDOW);
  Serial.print(F(" samples stepwin="));
  Serial.print(hTilt.stepWindow());
  Serial.print(F(" ms ramp="));
  Serial.print(rampOn ? F("on ") : F("off "));
  Serial.println(rampRate, 1);

  
  
  

  Serial.print(F("# lost="));
  Serial.print(lostFrames);
  Serial.print(F(" frames (longest run "));
  Serial.print(lostRunMax);
  Serial.println(F(" frames)"));

  Serial.println(F("# axis,frames,meanAbs,rmsAbs,maxAbs,stallPct,cmdMin,cmdMax,duMin,duAvg,duMax"));
  printAxis("tilt", hTilt);
  printAxis("pan",  hPan);

  bool anyStep = (hTilt.step().step != 0) || (hPan.step().step != 0);
  if (anyStep)
  {
    printStep("tilt", hTilt);
    printStep("pan",  hPan);
  }
  else
  {
    Serial.println(F("# STEP: none armed"));
  }

  printMove("tilt", hTilt);
  printMove("pan",  hPan);

  Serial.print(F("# loopHz="));
  Serial.print(loopHz, 1);
  Serial.print(F(" pixyFps="));
  Serial.print(pixyFps);
  Serial.print(F(" free="));
  Serial.println(freeMemory());
}


void resetMetrics()
{
  hPan.reset();
  hTilt.reset();
  bias     = 0;
  havePrev = false;
  lostFrames = 0;
  lostRun    = 0;
  lostRunMax = 0;
  parked     = false;
  rampOn     = false;
  rampDir    = 0;
  rampPos    = 0.0f;
  rampWarm   = 0;
  rampMoveArmed = false;
}

void setMode(uint8_t m)
{
  if (m < 1 || m > 6) return;

  mode = m;
  switch (m)
  {
    case 1: cPan = &panPid; cTilt = &tiltPid; modeName = "PID";      break;
    case 2: cPan = &panF1;  cTilt = &tiltF1;  modeName = "FLC_v1";   break;
    case 3: cPan = &panF2;  cTilt = &tiltF2;  modeName = "FLC_v2";   break;
    case 4: cPan = &panF3;  cTilt = &tiltF3;  modeName = "FLC_v3";   break;
    case 5: cPan = &panPid; cTilt = &tiltPid; modeName = "PID_I";    break;
    case 6: cPan = &panPid; cTilt = &tiltPid; modeName = "PID_FRAC"; break;
  }

  
  
  applyTuning();

  cPan->reset();
  cTilt->reset();
  
  cPan->setCmd(holdPanCmd);
  cTilt->setCmd(holdTiltCmd);

  hPan.reset();
  hTilt.reset();
  bias     = 0;
  havePrev = false;
  lostFrames = 0;
  lostRun    = 0;
  lostRunMax = 0;
  parked     = false;
  rampOn     = false;
  rampDir    = 0;
  rampPos    = 0.0f;
  rampWarm   = 0;
  rampMoveArmed = false;

  Serial.print(F("# mode "));
  Serial.print(mode);
  Serial.print(' ');
  Serial.println(modeName);
}


void applyTuning()
{
  int32_t panP = (int32_t)(tunePidP * PAN_RATIO + 0.5f);
  int32_t panD = (int32_t)(tunePidD * PAN_RATIO + 0.5f);
  int32_t pidI = (mode == 5) ? tunePidI : 0;
  bool    pidFrac = (mode == 6);
  panPid.setGains(panP, pidI, panD);
  tiltPid.setGains(tunePidP, pidI, tunePidD);
  panPid.setFrac(pidFrac);
  tiltPid.setFrac(pidFrac);

  float panK1 = tuneK1 * PAN_RATIO;
  float panDg = tuneD  * PAN_RATIO;

  
  panF2.setK1(panK1);  tiltF2.setK1(tuneK1);
  panF2.setD(panDg);   tiltF2.setD(tuneD);
  panF2.setK2Scale(tuneK2); tiltF2.setK2Scale(tuneK2);
  
  
  panF2.configure(eMaxPan, tuneDMax);  tiltF2.configure(eMaxTilt, tuneDMax);

  
  panF3.setK1(panK1);  tiltF3.setK1(tuneK1);
  panF3.setD(panDg);   tiltF3.setD(tuneD);
  panF3.setK2Scale(tuneK2); tiltF3.setK2Scale(tuneK2);
  panF3.setKi(tuneKi); tiltF3.setKi(tuneKi);
  panF3.setDa(tuneDa); tiltF3.setDa(tuneDa);
  panF3.configure(eMaxPan, tuneDMax);  tiltF3.configure(eMaxTilt, tuneDMax);

  Serial.print(F("# PID gains: P="));
  Serial.print(tunePidP);
  Serial.print(F(" D="));
  Serial.print(tunePidD);
  Serial.print(F("  pan P="));
  Serial.print(panP);
  Serial.print(F(" D="));
  Serial.print(panD);
  Serial.print(F(" I="));
  Serial.print(pidI);
  Serial.print(F(" F="));
  Serial.println(pidFrac ? 1 : 0);

  Serial.print(F("# FLC tuning: K1="));
  Serial.print(tuneK1, 3);
  Serial.print(F(" D="));
  Serial.print(tuneD, 3);
  Serial.print(F(" Ki="));
  Serial.print(tuneKi, 4);
  Serial.print(F(" Da="));
  Serial.print(tuneDa, 2);
  Serial.print(F(" dMax="));
  Serial.print(tuneDMax, 1);
  Serial.print(F("  pan K1="));
  Serial.print(panK1, 3);
  Serial.print(F(" D="));
  Serial.print(panDg, 3);
  Serial.print(F("  shape x"));
  Serial.println(tuneK2, 2);
}




void cyclePidP()
{
  static uint8_t i = 0;
  i = (uint8_t)((i + 1) % 10);
  switch (i)
  {
    case 0: tunePidP = 150; break;
    case 1: tunePidP = 200; break;
    case 2: tunePidP = 250; break;
    case 3: tunePidP = 300; break;
    case 4: tunePidP = 350; break;
    case 5: tunePidP = 400; break;
    case 6: tunePidP = 450; break;
    case 7: tunePidP = 500; break;
    case 8: tunePidP = 550; break;
    default: tunePidP = 650; break;
  }
  applyTuning();
}

void cyclePidD()
{
  static uint8_t i = 0;
  i = (uint8_t)((i + 1) % 9);
  switch (i)
  {
    case 0: tunePidD = 300;  break;
    case 1: tunePidD = 450;  break;
    case 2: tunePidD = 500;  break;   
    case 3: tunePidD = 600;  break;
    case 4: tunePidD = 750;  break;
    case 5: tunePidD = 900;  break;
    case 6: tunePidD = 1100; break;
    case 7: tunePidD = 1300; break;
    default: tunePidD = 1600; break;
  }
  applyTuning();
}

void cyclePidI()
{
  static uint8_t i = 0;
  i = (uint8_t)((i + 1) % 5);
  switch (i)
  {
    case 0: tunePidI = 0;   break;
    case 1: tunePidI = 16;  break;
    case 2: tunePidI = 32;  break;
    case 3: tunePidI = 64;  break;
    default: tunePidI = 128; break;
  }
  applyTuning();
}

void cycleK1()
{
  static uint8_t i = 0;
  i = (uint8_t)((i + 1) % 6);
  switch (i)
  {
    case 0: tuneK1 = 0.300f; break;
    case 1: tuneK1 = 0.391f; break;
    case 2: tuneK1 = 0.488f; break;
    case 3: tuneK1 = 0.600f; break;
    case 4: tuneK1 = 0.730f; break;
    default: tuneK1 = 0.900f; break;
  }
  applyTuning();
}

void cycleD()
{
  static uint8_t i = 0;
  i = (uint8_t)((i + 1) % 6);
  switch (i)
  {
    case 0: tuneD = 0.250f; break;
    case 1: tuneD = 0.391f; break;
    case 2: tuneD = 0.488f; break;
    case 3: tuneD = 0.700f; break;
    case 4: tuneD = 0.900f; break;
    default: tuneD = 1.100f; break;
  }
  applyTuning();
}

void cycleKi()
{
  static uint8_t i = 0;
  i = (uint8_t)((i + 1) % 5);
  switch (i)
  {
    case 0: tuneKi = 0.0f;    break;
    case 1: tuneKi = 0.002f;  break;
    case 2: tuneKi = 0.004f;  break;
    case 3: tuneKi = 0.008f;  break;
    default: tuneKi = 0.016f; break;
  }
  applyTuning();
}

void cycleDa()
{
  static uint8_t i = 0;
  i = (uint8_t)((i + 1) % 3);
  switch (i)
  {
    case 0: tuneDa = 1.0f; break;
    case 1: tuneDa = 0.7f; break;
    default: tuneDa = 0.4f; break;
  }
  applyTuning();
}



void cycleDMax()
{
  static uint8_t i = 0;
  i = (uint8_t)((i + 1) % 4);
  switch (i)
  {
    case 0: tuneDMax = 20.0f; break;
    case 1: tuneDMax = 8.0f;  break;
    case 2: tuneDMax = 4.0f;  break;
    default: tuneDMax = 2.0f; break;
  }
  applyTuning();
}

void cycleStep()
{
  
  
  
  static uint8_t i = 0;
  i = (uint8_t)((i + 1) % 6);
  switch (i)
  {
    case 0: stepPx = 10; break;
    case 1: stepPx = 20; break;
    case 2: stepPx = 40; break;
    case 3: stepPx = 60; break;
    case 4: stepPx = 80; break;
    default: stepPx = 100; break;
  }

  Serial.print(F("# step size = "));
  Serial.print(stepPx);
  Serial.println(F(" px (press 0 first for a clean one-shot step)"));
}

void cycleWindow()
{
  static uint8_t i = 0;
  i = (uint8_t)((i + 1) % 4);
  uint32_t ms;
  switch (i)
  {
    case 0: ms = 1000; break;
    case 1: ms = 1500; break;
    case 2: ms = 2000; break;
    default: ms = 3000; break;
  }
  hPan.setStepWindow(ms);
  hTilt.setStepWindow(ms);

  Serial.print(F("# step window = "));
  Serial.print(ms);
  Serial.println(F(" ms"));
}

void cycleRampRate()
{
  static uint8_t i = 0;
  i = (uint8_t)((i + 1) % 4);
  switch (i)
  {
    case 0: rampRate = 10.0f; break;
    case 1: rampRate = 20.0f; break;
    case 2: rampRate = 40.0f; break;
    default: rampRate = 60.0f; break;
  }

  Serial.print(F("# ramp rate = "));
  Serial.print(rampRate, 1);
  Serial.println(F(" px/s"));
}


void toggleAxis()
{
  if (rampOn)
  {
    Serial.println(F("# axis locked while a ramp runs"));
    return;
  }

  biasAxis = biasAxis ? 0 : 1;
  bias = 0;
  hPan.reset();
  hTilt.reset();

  Serial.print(F("# bias axis = "));
  Serial.print(axisName());
  Serial.println(F("  (steps + ramp)"));
}

void stepBy(int8_t dir)
{
  int32_t nb = bias + dir * stepPx;
  if (nb >  STEP_BIAS_MAX) nb =  STEP_BIAS_MAX;
  if (nb < -STEP_BIAS_MAX) nb = -STEP_BIAS_MAX;
  if (nb == bias) return;

  bias = nb;
  hPan.reset();
  hTilt.reset();

  AxisHarness &hAct = biasAxis ? hTilt : hPan;
  if (bias != 0)
    hAct.startStep(bias, millis());

  Serial.print(F("# step: "));
  Serial.print(axisName());
  Serial.print(F(" e_ctrl -> "));
  Serial.print(bias);
  Serial.println(F(" px"));
}


void stopRamp(bool toZero)
{
  if (rampMoveArmed)
  {
    hPan.markMoveEnd();
    hTilt.markMoveEnd();
  }
  rampOn        = false;
  rampDir       = 0;
  rampWarm      = 0;
  rampMoveArmed = false;

  if (toZero)
  {
    rampPos = 0.0f;
    bias    = 0;
  }
  else
  {
    rampPos = (float)bias;   
  }
}

void toggleRamp()
{
  if (rampOn)
  {
    stopRamp(false);
    Serial.print(F("# RAMP stopped, bias held at "));
    Serial.print(bias);
    Serial.println(F(" px"));
    return;
  }

  hPan.reset();
  hTilt.reset();
  bias       = 0;
  rampPos    = 0.0f;
  rampDir    = 1;
  rampOn     = true;
  rampWarm   = 0;
  rampMoveArmed = false;
  rampLastMs = millis();
  havePrev   = false;      

  Serial.print(F("# RAMP start axis="));
  Serial.print(axisName());
  Serial.print(F(" rate="));
  Serial.println(rampRate, 1);
}



void updateRamp()
{
  if (!rampOn) return;

  uint32_t now = millis();
  uint32_t dt  = now - rampLastMs;
  rampLastMs   = now;
  if (dt > 100) dt = 100;    

  rampPos += (float)rampDir * rampRate * (float)dt / 1000.0f;

  if (rampDir > 0 && rampPos >= RAMP_BOUND)
  {
    rampPos = RAMP_BOUND;
    rampDir = -1;
    if (rampMoveArmed)
    {
      hPan.markMoveEnd();
      hTilt.markMoveEnd();
    }
    Serial.println(F("# RAMP reverse"));
  }
  else if (rampDir < 0 && rampPos <= 0.0f)
  {
    rampPos = 0.0f;
    stopRamp(true);
    Serial.println(F("# RAMP end"));
    return;                  
  }

  bias = (int32_t)(rampPos + 0.5f);

  
  
  
  if (!rampMoveArmed && ++rampWarm >= RAMP_WARM)
  {
    rampMoveArmed = true;
    hPan.markMoveStart();
    hTilt.markMoveStart();
  }
}


void handleSerial()
{
  while (Serial.available() > 0)
  {
    char c = (char)Serial.read();
    switch (c)
    {
      case '1':
      case '2':
      case '3':
      case '4':
      case '5':
      case '6': setMode((uint8_t)(c - '0')); break;

      case '+': stepBy(+1); break;
      case '-': stepBy(-1); break;
      case 'b': cycleStep(); break;
      case 'x': toggleAxis(); break;

      case '0':
        stopRamp(true);
        hPan.reset();
        hTilt.reset();
        Serial.println(F("# bias cleared"));
        break;

      case 'r':
        resetMetrics();
        Serial.println(F("# metrics reset"));
        break;

      case 'p': printSummary(); break;
      case 's': printCsvHeader(); break;

      case 'c':
        csvOn = !csvOn;
        Serial.print(F("# csv "));
        Serial.println(csvOn ? F("on") : F("off"));
        break;

      case 'm':
        hPan.markMoveStart();
        hTilt.markMoveStart();
        Serial.println(F("# move window start"));
        break;

      case 'M':
        hPan.markMoveEnd();
        hTilt.markMoveEnd();
        Serial.println(F("# move window end"));
        break;

      case 'h':
      case '?': printHelp(); break;

      case 'g': cyclePidP(); break;
      case 'v': cyclePidD(); break;
      case 'I': cyclePidI(); break;
      case 'k': cycleK1(); break;
      case 'j': cycleD(); break;
      case 'i': cycleKi(); break;
      case 'f': cycleDa(); break;
      case 'y': cycleDMax(); break;
      case 'R': toggleRamp(); break;
      case 'T': cycleRampRate(); break;
      case 'w': cycleWindow(); break;

      case 'd': debugCamera(); break;

      default: break;   
    }
  }
}


static void printBlock(int i)
{
  Block &b = pixy.ccc.blocks[i];
  Serial.print(F("  #"));
  Serial.print(i);
  Serial.print(F(" sig="));
  Serial.print(b.m_signature);
  Serial.print(F(" x="));
  Serial.print(b.m_x);
  Serial.print(F(" y="));
  Serial.print(b.m_y);
  Serial.print(F(" w="));
  Serial.print(b.m_width);
  Serial.print(F(" h="));
  Serial.print(b.m_height);
  Serial.print(F(" age="));
  Serial.println(b.m_age);
}

static void debugCamera()
{
  Serial.println(F("# --- camera diagnostics ---"));
  Serial.print(F("# frame "));
  Serial.print(pixy.frameWidth);
  Serial.print('x');
  Serial.print(pixy.frameHeight);
  Serial.print(F("  target sigmap=0x"));
  Serial.println(TARGET_SIGMAP, HEX);

  int8_t nAll = pixy.ccc.getBlocks(true, CCC_SIG_ALL, 5);
  Serial.print(F("# blocks ANY signature: n="));
  Serial.print((int)nAll);
  if (nAll < 0)
  {
    Serial.print(F(" error="));
    Serial.print((int)nAll);
    Serial.println(F("  -> getBlocks failed: wrong program or link error"));
  }
  else
  {
    Serial.println();
    for (int i = 0; i < nAll && i < 5; i++) printBlock(i);
    if (nAll == 0)
      Serial.println(F("#   camera sees NO blobs at all -> target, lighting, focus"));
  }

  int8_t n1 = pixy.ccc.getBlocks(true, TARGET_SIGMAP, 5);
  Serial.print(F("# blocks sigmap=0x"));
  Serial.print(TARGET_SIGMAP, HEX);
  Serial.print(F(": n="));
  Serial.print((int)n1);
  if (n1 < 0)
  {
    Serial.print(F(" error="));
    Serial.println((int)n1);
  }
  else
  {
    Serial.println();
    for (int i = 0; i < n1 && i < 5; i++) printBlock(i);
  }

  if (nAll > 0 && n1 == 0)
    Serial.println(F("# DIAGNOSIS: blobs exist but none match sig 1"
                     " -> signature 1 is not taught, or wrong colour"));

  Serial.print(F("# cam fps="));
  Serial.println(pixy.getFPS());

  havePrev = false;   
}


void setup()
{
  Serial.begin(115200);

  Serial.println(F("# Pixy2 PID vs FLC bench harness, generation 4"));
  Serial.print(F("# sizeof PIDLoop="));
  Serial.print((int)sizeof(PIDLoop));
  Serial.print(F(" TunablePid="));
  Serial.print((int)sizeof(TunablePid));
  Serial.print(F(" FuzzyController="));
  Serial.print((int)sizeof(FuzzyController));
  Serial.print(F(" FuzzyControllerV2="));
  Serial.print((int)sizeof(FuzzyControllerV2));
  Serial.print(F(" FuzzyControllerV3="));
  Serial.println((int)sizeof(FuzzyControllerV3));

  int8_t rInit = pixy.init();

  
  
  
  int8_t rVer = pixy.getVersion();
  if (rVer >= 0 && pixy.version)
  {
    Serial.print(F("# pixy hw=0x"));
    Serial.print(pixy.version->hardware, HEX);
    Serial.print(F(" fw="));
    Serial.print(pixy.version->firmwareMajor);
    Serial.print('.');
    Serial.print(pixy.version->firmwareMinor);
    Serial.print('.');
    Serial.print(pixy.version->firmwareBuild);
    Serial.print(F(" type="));
    for (uint8_t i = 0; i < sizeof(pixy.version->firmwareType); i++)
    {
      char c = pixy.version->firmwareType[i];
      if (c == '\0') break;
      Serial.print(c);
    }
    Serial.println();
  }
  else
  {
    Serial.print(F("# getVersion failed: "));
    Serial.println((int)rVer);
  }

  int8_t rProg = pixy.changeProg("color_connected_components");
  int8_t rRes  = pixy.getResolution();   

  Serial.print(F("# pixy init="));
  Serial.print((int)rInit);
  Serial.print(F(" changeProg="));
  Serial.print((int)rProg);
  Serial.print(F(" getResolution="));
  Serial.print((int)rRes);
  Serial.println(F("  (0 = OK, -1 = error, -4 = timeout)"));

  if (rInit != 0 || rProg != 0 || rRes != 0)
    Serial.println(F("# WARN camera init/program failed: check the 6-pin SPI cable"));

  
  eMaxPan  = (float)pixy.frameWidth  / 2.0f;
  eMaxTilt = (float)pixy.frameHeight / 2.0f;
  if (eMaxPan  < 1.0f) eMaxPan  = 158.0f;
  if (eMaxTilt < 1.0f) eMaxTilt = 104.0f;

  applyTuning();

  pidCloneCheck();
  selfTest();

  Serial.print(F("# frame "));
  Serial.print(pixy.frameWidth);
  Serial.print('x');
  Serial.print(pixy.frameHeight);
  Serial.print(F("  E_MAX pan="));
  Serial.print(eMaxPan, 1);
  Serial.print(F(" tilt="));
  Serial.print(eMaxTilt, 1);
  Serial.print(F("  free="));
  Serial.println(freeMemory());

  setMode(1);
  printCsvHeader();
  printHelp();
}

void loop()
{
  handleSerial();
  updateRamp();

  uint32_t tStart = micros();
  if (lastLoopUs != 0)
  {
    float hz = 1000000.0f / (float)(tStart - lastLoopUs);
    loopHz = (loopHz == 0.0f) ? hz : (0.9f * loopHz + 0.1f * hz);
  }
  lastLoopUs = tStart;

  int8_t nBlk = pixy.ccc.getBlocks(true, TARGET_SIGMAP, MAX_BLOCKS);

  if (nBlk > 0)
  {
    lastSeenMs = millis();
  }
  else
  {
    
    
    uint32_t nowMs = millis();
    if (nBlk < 0)
    {
      blockErrs++;
      if (nowMs - lastErrMs > 1000)
      {
        lastErrMs = nowMs;
        Serial.print(F("# getBlocks error "));
        Serial.print((int)nBlk);
        Serial.print(F(" (total "));
        Serial.print(blockErrs);
        Serial.println(F("): press d"));
      }
    }
    else if (nowMs - lastSeenMs > 3000 && nowMs - lastWarnMs > 5000)
    {
      lastWarnMs = nowMs;
      Serial.println(F("# WARN no block with the target signature for >3 s (press d)"));
    }
  }

  if (pixy.ccc.numBlocks > 0)
  {
    int32_t pe = (int32_t)pixy.frameWidth / 2 - (int32_t)pixy.ccc.blocks[0].m_x;
    int32_t te = (int32_t)pixy.ccc.blocks[0].m_y - (int32_t)pixy.frameHeight / 2;

    
    int32_t pde = havePrev ? (pe - prevPanE)  : 0;
    int32_t tde = havePrev ? (te - prevTiltE) : 0;
    prevPanE  = pe;
    prevTiltE = te;
    havePrev  = true;

    
    int32_t pec = pe + (biasAxis ? 0 : bias);
    int32_t tec = te + (biasAxis ? bias : 0);

    uint32_t u0 = micros();
    cPan->update(pec);
    uint32_t pdu = micros() - u0;

    u0 = micros();
    cTilt->update(tec);
    uint32_t tdu = micros() - u0;

    int32_t pcmd = cPan->cmd();
    int32_t tcmd = cTilt->cmd();
    pixy.setServos((uint16_t)pcmd, (uint16_t)tcmd);
    holdPanCmd  = pcmd;
    holdTiltCmd = tcmd;

    lostRun = 0;
    if (parked) parked = false;   

    uint32_t now = millis();
    hPan.record(pec, pcmd, pdu, now);
    hTilt.record(tec, tcmd, tdu, now);

    if (csvOn)
    {
      if (++csvCnt >= CSV_EVERY)
      {
        csvCnt = 0;
        printCsv(now, pe, pec, pde, te, tec, tde, pcmd, tcmd, pdu, tdu);
      }
    }
  }
  else
  {
    
    
    
    
    
    lostFrames++;
    if (lostRun < 255) lostRun++;
    if (lostRun > lostRunMax) lostRunMax = lostRun;

    if (lostRun == LOST_PARK_FRAMES)
    {
      cPan->reset();
      cTilt->reset();
      holdPanCmd  = cPan->cmd();
      holdTiltCmd = cTilt->cmd();
      havePrev    = false;      
      parked      = true;
    }

    pixy.setServos((uint16_t)holdPanCmd, (uint16_t)holdTiltCmd);
  }

  if (millis() - lastFpsMs >= FPS_PERIOD_MS)
  {
    lastFpsMs = millis();
    pixyFps   = pixy.getFPS();
  }
}
