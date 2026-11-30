





























































#ifndef FUZZYCONTROLLER_V2_H
#define FUZZYCONTROLLER_V2_H

#include <TPixy2.h>






#ifndef FLC2_K1
#define FLC2_K1 (0.488f)       
#endif

#ifndef FLC2_D
#define FLC2_D (0.488f)        
#endif

#ifndef FLC2_DMAX
#define FLC2_DMAX (20.0f)      
#endif

class FuzzyControllerV2
{
public:
  FuzzyControllerV2(float eMax = 104.0f, float dMax = FLC2_DMAX, bool servo = true)
  {
    m_servo = servo;
    m_eMax  = (eMax  > 1.0f) ? eMax  : 1.0f;
    m_dMax  = (dMax  > 0.5f) ? dMax  : 0.5f;
    m_k1    = -FLC2_K1;
    m_d     = -FLC2_D;
    m_k2Scale = 1.0f;

    rebuildK2();

    reset();
  }

  
  
  void configure(float eMax, float dMax)
  {
    if (eMax > 1.0f) m_eMax = eMax;
    if (dMax > 0.5f) m_dMax = dMax;
  }

  void reset()
  {
    if (m_servo)
      m_command = PIXY_RCS_CENTER_POS;
    else
      m_command = 0;

    m_prevError = 0x80000000L;
    m_lastU     = 0;
  }

  void update(int32_t error)
  {
    int32_t deltaError = 0;
    if (m_prevError != 0x80000000L)
      deltaError = error - m_prevError;

    int32_t u = fuzzySugeno(error, deltaError);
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

  
  
  
  void  setK1(float k1)              { m_k1 = -((k1 < 0.0f) ? -k1 : k1); }
  float getK1() const                { return -m_k1; }

  
  
  void  setD(float d)                { m_d = -((d < 0.0f) ? -d : d); rebuildK2(); }
  float getD() const                 { return -m_d; }

  
  
  
  
  void  setK2(uint8_t i, float v)
  {
    if (i < 9) m_k2[i] = m_d * ((v < 0.0f) ? -v : v) * m_k2Scale;
  }
  float getK2(uint8_t i) const
  {
    float s = m_d * m_k2Scale;
    return (i < 9 && s != 0.0f) ? m_k2[i] / s : 0.0f;
  }

  
  
  void  setK2Scale(float s)          { m_k2Scale = (s < 0.0f) ? -s : s; rebuildK2(); }
  void  setK2DefaultScale(float s)   { setK2Scale(s); }   

  void  setRange(float eMax, float dMax) { configure(eMax, dMax); }

  int32_t m_command;   
  int32_t m_lastU;     

private:
  bool  m_servo;
  float m_eMax;
  float m_dMax;
  float m_k1;
  float m_d;
  float m_k2Scale;
  float m_k2[9];
  int32_t m_prevError;

  
  
  
  
  
  
  
  void rebuildK2()
  {
    static const float shape[9] = {
      
      1.50f, 0.60f, 2.40f,   
      1.35f, 0.30f, 1.35f,   
      2.40f, 0.60f, 1.50f    
    };
    for (uint8_t i = 0; i < 9; i++)
      m_k2[i] = m_d * shape[i] * m_k2Scale;
  }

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

  int32_t fuzzySugeno(int32_t e, int32_t de)
  {
    
    float en = clampf((float)e  / m_eMax, -1.0f, 1.0f);
    float dn = clampf((float)de / m_dMax, -1.0f, 1.0f);

    
    float eN = mfTri(en, -1.4f, -0.7f, 0.0f);
    float eZ = mfTri(en, -0.7f,  0.0f, 0.7f);
    float eP = mfTri(en,  0.0f,  0.7f, 1.4f);

    float dN = mfTri(dn, -1.4f, -0.7f, 0.0f);
    float dZ = mfTri(dn, -0.7f,  0.0f, 0.7f);
    float dP = mfTri(dn,  0.0f,  0.7f, 1.4f);

    
    float w[9];
    w[0] = eN * dN;  w[1] = eN * dZ;  w[2] = eN * dP;
    w[3] = eZ * dN;  w[4] = eZ * dZ;  w[5] = eZ * dP;
    w[6] = eP * dN;  w[7] = eP * dZ;  w[8] = eP * dP;

    float sumW = 0.0f;
    for (uint8_t i = 0; i < 9; i++) sumW += w[i];

    if (sumW < 1e-6f)   
      return 0;

    
    
    
    float ec = clampf((float)e,  -m_eMax, m_eMax);
    float dc = clampf((float)de, -m_dMax, m_dMax);

    float acc = 0.0f;
    for (uint8_t i = 0; i < 9; i++)
      acc += w[i] * (m_k1 * ec + m_k2[i] * dc);

    float out = acc / sumW;

    
    return -(int32_t)out;
  }
};

#endif 
