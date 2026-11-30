












































































#ifndef FUZZYCONTROLLER_V3_H
#define FUZZYCONTROLLER_V3_H

#include <TPixy2.h>

#ifndef FLC3_K1
#define FLC3_K1   (0.488f)     
#endif
#ifndef FLC3_D
#define FLC3_D    (0.488f)     
#endif
#ifndef FLC3_DMAX
#define FLC3_DMAX (20.0f)      
#endif
#ifndef FLC3_KI
#define FLC3_KI   (0.0f)       
#endif
#ifndef FLC3_ILIM
#define FLC3_ILIM (300.0f)     
#endif
#ifndef FLC3_I_GATE_E
#define FLC3_I_GATE_E  (16)    
#endif
#ifndef FLC3_I_GATE_DE
#define FLC3_I_GATE_DE (4.0f)  
#endif
















class FuzzyControllerV3
{
public:
  FuzzyControllerV3(float eMax = 104.0f, float dMax = FLC3_DMAX, bool servo = true)
  {
    m_servo   = servo;
    m_eMax    = (eMax > 1.0f) ? eMax : 1.0f;
    m_dMax    = (dMax > 0.5f) ? dMax : 0.5f;
    m_k1      = FLC3_K1;
    m_d       = FLC3_D;
    m_k2Scale = 1.0f;
    m_ki      = FLC3_KI;
    m_iLim    = FLC3_ILIM;
    m_da      = 1.0f;

    reset();
  }

  void configure(float eMax, float dMax)
  {
    if (eMax > 1.0f) m_eMax = eMax;
    if (dMax > 0.5f) m_dMax = dMax;
  }

  void reset()
  {
    m_command   = m_servo ? PIXY_RCS_CENTER_POS : 0;
    m_prevError = 0x80000000L;
    m_acc       = 0.0f;
    m_iSum      = 0.0f;
    m_deF       = 0.0f;
    m_lastU     = 0;
  }

  void update(int32_t error)
  {
    int32_t de = 0;
    if (m_prevError != 0x80000000L)
      de = error - m_prevError;

    
    if (m_da >= 0.999f)
      m_deF = (float)de;
    else
      m_deF += m_da * ((float)de - m_deF);

    float inc = fuzzySugeno((float)error, m_deF);

    
    bool inGate = (error <=  FLC3_I_GATE_E) && (error >= -FLC3_I_GATE_E) &&
                  (m_deF <= FLC3_I_GATE_DE) && (m_deF >= -FLC3_I_GATE_DE);
    bool atRail = ((m_command >= PIXY_RCS_MAX_POS && inc > 0.0f) ||
                   (m_command <= PIXY_RCS_MIN_POS && inc < 0.0f));

    if (m_ki > 0.0f && inGate && !atRail)
    {
      m_iSum += (float)error;
      if (m_iSum >  m_iLim) m_iSum =  m_iLim;
      if (m_iSum < -m_iLim) m_iSum = -m_iLim;
      inc += m_ki * m_iSum;
    }
    else
    {
      m_iSum *= 0.90f;
      if (m_iSum > -0.5f && m_iSum < 0.5f) m_iSum = 0.0f;
    }

    
    
    m_iAcc = m_iSum;
    m_acc += inc;
    int32_t u = (int32_t)m_acc;
    m_acc -= (float)u;
    m_lastU = u;

    if (m_servo)
    {
      m_command += u;
      if (m_command > PIXY_RCS_MAX_POS)
        m_command = PIXY_RCS_MAX_POS;
      else if (m_command < PIXY_RCS_MIN_POS)
        m_command = PIXY_RCS_MIN_POS;
    }
    else
    {
      m_command = u;
    }

    m_prevError = error;
  }

  
  void  setK1(float v)      { m_k1 = (v < 0.0f) ? -v : v; }
  float getK1() const       { return m_k1; }

  void  setD(float v)       { m_d = (v < 0.0f) ? -v : v; }
  float getD() const        { return m_d; }

  void  setK2Scale(float v) { m_k2Scale = (v < 0.0f) ? -v : v; }
  float getK2Scale() const  { return m_k2Scale; }

  void  setKi(float v)      { m_ki = (v < 0.0f) ? -v : v; }
  float getKi() const       { return m_ki; }

  void  setILim(float v)    { m_iLim = (v < 10.0f) ? 10.0f : v; }
  float getILim() const     { return m_iLim; }

  
  void  setDa(float v)
  {
    if (v <= 0.0f)  v = 1.0f;
    if (v >  1.0f)  v = 1.0f;
    m_da = v;
  }
  float getDa() const       { return m_da; }

  void  setRange(float eMax, float dMax) { configure(eMax, dMax); }

  int32_t m_command;   
  int32_t m_lastU;     
  float   m_iAcc;      

private:
  bool  m_servo;
  float m_eMax;
  float m_dMax;
  float m_k1;
  float m_d;
  float m_k2Scale;
  float m_ki;
  float m_iLim;
  float m_da;
  float m_iSum;
  float m_deF;
  float m_acc;
  int32_t m_prevError;

  static float clampf(float x, float lo, float hi)
  {
    if (x < lo) return lo;
    if (x > hi) return hi;
    return x;
  }

  static float mfTri(float x, float a, float b, float c)
  {
    if (x <= a || x >= c) return 0.0f;
    if (x == b) return 1.0f;
    if (x < b)  return (x - a) / (b - a);
    return (c - x) / (c - b);
  }

  
  float fuzzySugeno(float e, float de)
  {
    float en = clampf(e  / m_eMax, -1.0f, 1.0f);
    float dn = clampf(de / m_dMax, -1.0f, 1.0f);

    float eN = mfTri(en, -1.4f, -0.7f, 0.0f);
    float eZ = mfTri(en, -0.7f,  0.0f, 0.7f);
    float eP = mfTri(en,  0.0f,  0.7f, 1.4f);

    float dN = mfTri(dn, -1.4f, -0.7f, 0.0f);
    float dZ = mfTri(dn, -0.7f,  0.0f, 0.7f);
    float dP = mfTri(dn,  0.0f,  0.7f, 1.4f);

    
    
    float sumW = (eN + eZ + eP) * (dN + dZ + dP);
    if (sumW < 1e-6f)   
      return 0.0f;

    float ec = clampf(e,  -m_eMax, m_eMax);
    float dc = clampf(de, -m_dMax, m_dMax);

    
    
    float sw = eN * (1.50f * dN + 0.60f * dZ + 2.40f * dP)   
             + eZ * (1.35f * dN + 0.30f * dZ + 1.35f * dP)   
             + eP * (2.40f * dN + 0.60f * dZ + 1.50f * dP);  
    float S = sw / sumW;

    return m_k1 * ec + m_d * m_k2Scale * S * dc;
  }
};

#endif 
