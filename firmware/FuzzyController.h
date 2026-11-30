//
// begin license header
//
// This file is part of Pixy CMUcam5 or "Pixy" for short
//
// All Pixy source code is provided under the terms of the
// GNU General Public License v2 (http://www.gnu.org/licenses/gpl-2.0.html).
// Those wishing to use Pixy source code, software and/or
// technologies under different licensing terms should contact us at
// cmucam@cs.cmu.edu. Such licensing terms are available for
// all portions of the Pixy codebase presented here.
//
// end license header















#ifndef FUZZYCONTROLLER_H
#define FUZZYCONTROLLER_H

#include <TPixy2.h>


class FuzzyController
{
public:
  FuzzyController(bool servo = true)
  {
    m_servo = servo;
    reset();
  }

  void reset()
  {
    if (m_servo)
      m_command = PIXY_RCS_CENTER_POS;
    else
      m_command = 0;

    m_prevError = 0x80000000L;
  }

  void update(int32_t error)
  {
    int32_t deltaError = 0;
    if (m_prevError != 0x80000000L)
      deltaError = error - m_prevError;

    int32_t u = fuzzySugeno(error, deltaError);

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

  int32_t m_command;

private:
  bool m_servo;
  int32_t m_prevError;

  
  float mfTri(int32_t x, int32_t a, int32_t b, int32_t c)
  {
    if (x <= a || x >= c) return 0.0f;
    else if (x == b) return 1.0f;
    else if (x < b) return (float)(x - a) / (float)(b - a);
    else return (float)(c - x) / (float)(c - b);
  }

  
  int32_t fuzzySugeno(int32_t e, int32_t de)
  {
    
    float eNeg = mfTri(e, -320, -160, 0);
    float eZero = mfTri(e, -160, 0, 160);
    float ePos = mfTri(e, 0, 160, 320);

    
    float deNeg = mfTri(de, -200, -100, 0);
    float deZero = mfTri(de, -100, 0, 100);
    float dePos = mfTri(de, 0, 100, 200);

    
    
    float w1 = eNeg * deNeg;  float z1 = -0.8f*e - 0.2f*de;
    float w2 = eNeg * deZero; float z2 = -0.9f*e;
    float w3 = eNeg * dePos;  float z3 = -0.7f*e - 0.3f*de;

    float w4 = eZero * deNeg; float z4 = -0.2f*de;
    float w5 = eZero * deZero;float z5 = 0;
    float w6 = eZero * dePos; float z6 = -0.2f*de;

    float w7 = ePos * deNeg;  float z7 = -0.7f*e - 0.3f*de;
    float w8 = ePos * deZero; float z8 = -0.9f*e;
    float w9 = ePos * dePos;  float z9 = -0.8f*e - 0.2f*de;

    
    float sumW = w1+w2+w3+w4+w5+w6+w7+w8+w9;
    if (sumW < 1e-6) return 0;

    float out = (w1*z1 + w2*z2 + w3*z3 +
                 w4*z4 + w5*z5 + w6*z6 +
                 w7*z7 + w8*z8 + w9*z9) / sumW;

    return -(int32_t)out;
  }
};

#endif
