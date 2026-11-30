






























#ifndef TRACKING_HARNESS_H
#define TRACKING_HARNESS_H

#include <Arduino.h>

#ifndef SS_WINDOW
#define SS_WINDOW 96               
#endif
#ifndef STEP_WINDOW_MS
#define STEP_WINDOW_MS 3000UL      
#endif
#ifndef SETTLE_BAND_PX
#define SETTLE_BAND_PX 20          
#endif
#ifndef RISE_FRACTION
#define RISE_FRACTION 10           
#endif

struct StepTrace
{
  bool     active;      
  bool     done;        
  int32_t  step;        
  uint32_t t0;          
  bool     crossed;     
  int32_t  minNorm;     
  bool     riseDone;
  uint32_t riseMs;
  int32_t  settleMs;    
};

class AxisHarness
{
public:
  AxisHarness() { m_windowMs = STEP_WINDOW_MS; reset(); }

  
  
  
  void setStepWindow(uint32_t ms)
  {
    if (ms >= 200) m_windowMs = ms;
  }
  uint32_t stepWindow() const { return m_windowMs; }

  void reset()
  {
    m_head   = 0;
    m_n      = 0;
    m_frames = 0;
    m_stalls = 0;
    m_duSum  = 0;
    m_duN    = 0;
    m_duMin  = 0xFFFFFFFFUL;
    m_duMax  = 0;
    m_cmdMin = 32767;
    m_cmdMax = -32768;
    m_maxAbs = 0;
    m_prevCmd = 0;
    m_haveCmd = false;
    m_moving  = false;
    m_moveSum = 0;
    m_moveN   = 0;
    m_moveMax = 0;

    m_step = StepTrace();
    m_step.settleMs = -1;
  }

  
  
  void startStep(int32_t stepPx, uint32_t nowMs)
  {
    m_step.active    = (stepPx != 0);
    m_step.done      = false;
    m_step.step      = stepPx;
    m_step.t0        = nowMs;
    m_step.crossed   = false;
    m_step.minNorm   = 0;
    m_step.riseDone  = false;
    m_step.riseMs    = 0;
    m_step.settleMs  = -1;
    m_stepWin        = m_windowMs;   
  }

  
  
  
  
  
  void record(int32_t e, int32_t cmd, uint32_t duUs, uint32_t nowMs)
  {
    
    int32_t ec = e;
    if (ec >  32767) ec =  32767;
    if (ec < -32768) ec = -32768;
    m_buf[m_head] = (int16_t)ec;
    m_head = (uint8_t)((m_head + 1) % SS_WINDOW);
    if (m_n < SS_WINDOW) m_n++;

    
    int32_t a = (e < 0) ? -e : e;
    if (a > m_maxAbs) m_maxAbs = a;

    
    
    if (m_haveCmd && cmd == m_prevCmd && a > 0) m_stalls++;
    m_prevCmd = cmd;
    m_haveCmd = true;

    if (cmd < m_cmdMin) m_cmdMin = cmd;
    if (cmd > m_cmdMax) m_cmdMax = cmd;

    if (duUs < m_duMin) m_duMin = duUs;
    if (duUs > m_duMax) m_duMax = duUs;
    m_duSum += duUs;
    m_duN++;

    m_frames++;

    if (m_moving)
    {
      m_moveSum += a;
      m_moveN++;
      if (a > m_moveMax) m_moveMax = a;
    }

    
    if (m_step.active)
    {
      uint32_t t  = nowMs - m_step.t0;
      int32_t  sg = (m_step.step > 0) ? 1 : -1;
      int32_t  en = e * sg;                       
      int32_t  as = (m_step.step > 0) ? m_step.step : -m_step.step;
      int32_t  ae = (en < 0) ? -en : en;

      if (!m_step.riseDone && ae <= as / RISE_FRACTION)
      {
        m_step.riseDone = true;
        m_step.riseMs   = t;
      }

      if (en <= 0) m_step.crossed = true;
      if (m_step.crossed && en < m_step.minNorm) m_step.minNorm = en;

      
      
      int32_t band = (as / 2 < SETTLE_BAND_PX) ? (as / 2) : SETTLE_BAND_PX;
      if (ae > band)
        m_step.settleMs = -1;                  
      else if (m_step.settleMs < 0)
        m_step.settleMs = (int32_t)t;          

      if (t >= m_stepWin)
      {
        m_step.active = false;
        m_step.done   = true;
      }
    }
  }

  void markMoveStart() { m_moving = true;  m_moveSum = 0; m_moveN = 0; m_moveMax = 0; }
  void markMoveEnd()   { m_moving = false; }

  
  uint32_t frames() const { return m_frames; }
  uint32_t stalls() const { return m_stalls; }
  int32_t  maxAbs() const { return m_maxAbs; }
  int32_t  cmdMin() const { return m_cmdMin; }
  int32_t  cmdMax() const { return m_cmdMax; }
  uint32_t duMin()  const { return (m_duMin == 0xFFFFFFFFUL) ? 0 : m_duMin; }
  uint32_t duMax()  const { return m_duMax; }
  float    duAvg()  const { return m_duN ? (float)m_duSum / (float)m_duN : 0.0f; }

  float stallPercent() const
  {
    return m_frames ? (100.0f * (float)m_stalls / (float)m_frames) : 0.0f;
  }

  float windowMeanAbs() const
  {
    if (!m_n) return 0.0f;
    uint32_t s = 0;
    for (uint8_t i = 0; i < m_n; i++)
    {
      int32_t v = m_buf[i];
      s += (uint32_t)((v < 0) ? -v : v);
    }
    return (float)s / (float)m_n;
  }

  float windowRms() const
  {
    if (!m_n) return 0.0f;
    uint32_t s = 0;
    for (uint8_t i = 0; i < m_n; i++)
    {
      int32_t v = m_buf[i];
      s += (uint32_t)(v * v);
    }
    return sqrt((float)s / (float)m_n);
  }

  uint32_t moveFrames() const { return m_moveN; }
  float    moveMeanAbs() const
  {
    return m_moveN ? (float)m_moveSum / (float)m_moveN : 0.0f;
  }
  int32_t  moveMax() const { return m_moveMax; }

  const StepTrace &step() const { return m_step; }

private:
  int16_t  m_buf[SS_WINDOW];
  uint8_t  m_head;
  uint8_t  m_n;

  uint32_t m_frames;
  uint32_t m_stalls;
  uint32_t m_duSum;
  uint32_t m_duN;
  uint32_t m_duMin;
  uint32_t m_duMax;

  int32_t  m_cmdMin;
  int32_t  m_cmdMax;
  int32_t  m_maxAbs;
  int32_t  m_prevCmd;
  bool     m_haveCmd;

  bool     m_moving;
  uint32_t m_moveSum;
  uint32_t m_moveN;
  int32_t  m_moveMax;

  uint32_t m_windowMs;   
  uint32_t m_stepWin;    

  StepTrace m_step;
};

#endif 
