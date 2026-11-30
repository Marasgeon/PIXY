

#ifndef FUZZY_LOOP_H
#define FUZZY_LOOP_H

#include <TPixy2.h>

#define FUZZY_SETS 5
#define MAX_RULES 25
#define FUZZY_MAX_ERROR 160  

enum MembershipType {
  TRIANGULAR,
  TRAPEZOIDAL
};

struct FuzzySet {
  int16_t a, b, c, d;  
  MembershipType type;
};

struct FuzzyRule {
  uint8_t error_set;     
  uint8_t delta_set;     
  uint8_t output_set;    
};

class FuzzyLoop
{
public:
  FuzzyLoop(bool servo = true)
  {
    m_servo = servo;
    initializeFuzzySets();
    initializeRules();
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
    if (m_prevError != 0x80000000L) {
      deltaError = error - m_prevError;
    }
    m_prevError = error;

    
    float normError = constrain(error, -FUZZY_MAX_ERROR, FUZZY_MAX_ERROR) / (float)FUZZY_MAX_ERROR;
    float normDelta = constrain(deltaError, -FUZZY_MAX_ERROR, FUZZY_MAX_ERROR) / (float)FUZZY_MAX_ERROR;

    
    float errorMembership[FUZZY_SETS];
    float deltaMembership[FUZZY_SETS];
    
    fuzzify(normError, m_errorSets, errorMembership);
    fuzzify(normDelta, m_deltaSets, deltaMembership);

    
    float outputMembership[FUZZY_SETS] = {0};
    
    for (uint8_t i = 0; i < m_numRules; i++) {
      float ruleStrength = min(errorMembership[m_rules[i].error_set], 
                              deltaMembership[m_rules[i].delta_set]);
      outputMembership[m_rules[i].output_set] = max(outputMembership[m_rules[i].output_set], 
                                                   ruleStrength);
    }

    
    float numerator = 0;
    float denominator = 0;
    
    for (uint8_t i = 0; i < FUZZY_SETS; i++) {
      if (outputMembership[i] > 0) {
        float centroid = getCentroid(m_outputSets[i]);
        numerator += centroid * outputMembership[i];
        denominator += outputMembership[i];
      }
    }

    if (denominator > 0) {
      float fuzzyOutput = numerator / denominator;
      
      
      if (m_servo) {
        
        int32_t delta_command = (int32_t)(fuzzyOutput * 200); 
        m_command += delta_command;
        
        
        if (m_command > PIXY_RCS_MAX_POS) 
          m_command = PIXY_RCS_MAX_POS;
        else if (m_command < PIXY_RCS_MIN_POS) 
          m_command = PIXY_RCS_MIN_POS;
      } else {
        
        m_command = (int32_t)(fuzzyOutput * 255); 
      }
    }
  }

  int32_t m_command;

private:
  bool m_servo;
  int32_t m_prevError;
  uint8_t m_numRules;

  
  FuzzySet m_errorSets[FUZZY_SETS];
  FuzzySet m_deltaSets[FUZZY_SETS]; 
  FuzzySet m_outputSets[FUZZY_SETS];
  FuzzyRule m_rules[MAX_RULES];

  void initializeFuzzySets()
  {
    
    m_errorSets[0] = {-100, -100, -60, -20, TRAPEZOIDAL}; 
    m_errorSets[1] = {-60, -30, -10, 0, TRIANGULAR};      
    m_errorSets[2] = {-20, -5, 5, 20, TRIANGULAR};        
    m_errorSets[3] = {0, 10, 30, 60, TRIANGULAR};         
    m_errorSets[4] = {20, 60, 100, 100, TRAPEZOIDAL};     

    
    for (uint8_t i = 0; i < FUZZY_SETS; i++) {
      m_deltaSets[i] = m_errorSets[i];
    }

    
    m_outputSets[0] = {-100, -100, -60, -20, TRAPEZOIDAL}; 
    m_outputSets[1] = {-60, -30, -10, 0, TRIANGULAR};      
    m_outputSets[2] = {-15, -3, 3, 15, TRIANGULAR};        
    m_outputSets[3] = {0, 10, 30, 60, TRIANGULAR};         
    m_outputSets[4] = {20, 60, 100, 100, TRAPEZOIDAL};     
  }

  void initializeRules()
  {
    
    FuzzyRule rules[] = {
      
      
      {0, 0, 4}, {0, 1, 4}, {0, 2, 3}, {0, 3, 3}, {0, 4, 2}, 
      {1, 0, 4}, {1, 1, 3}, {1, 2, 3}, {1, 3, 2}, {1, 4, 1}, 
      {2, 0, 3}, {2, 1, 2}, {2, 2, 2}, {2, 3, 2}, {2, 4, 1}, 
      {3, 0, 2}, {3, 1, 1}, {3, 2, 1}, {3, 3, 1}, {3, 4, 0}, 
      {4, 0, 2}, {4, 1, 1}, {4, 2, 1}, {4, 3, 0}, {4, 4, 0}  
    };

    m_numRules = sizeof(rules) / sizeof(FuzzyRule);
    for (uint8_t i = 0; i < m_numRules; i++) {
      m_rules[i] = rules[i];
    }
  }

  void fuzzify(float input, FuzzySet* sets, float* membership)
  {
    
    float scaledInput = input * 100.0f;
    
    for (uint8_t i = 0; i < FUZZY_SETS; i++) {
      membership[i] = calculateMembership(scaledInput, sets[i]);
    }
  }

  float calculateMembership(float x, const FuzzySet& set)
  {
    if (set.type == TRIANGULAR) {
      if (x <= set.a || x >= set.d) return 0.0f;
      if (x >= set.b && x <= set.c) return 1.0f;
      if (x < set.b) return (x - set.a) / (float)(set.b - set.a);
      return (set.d - x) / (float)(set.d - set.c);
    } else { 
      if (x <= set.a || x >= set.d) return 0.0f;
      if (x >= set.b && x <= set.c) return 1.0f;
      if (x < set.b) return (x - set.a) / (float)(set.b - set.a);
      return (set.d - x) / (float)(set.d - set.c);
    }
  }

  float getCentroid(const FuzzySet& set)
  {
    
    if (set.type == TRIANGULAR) {
      return (set.a + set.b + set.c + set.d) / 4.0f;
    } else { 
      return (set.b + set.c) / 2.0f;
    }
  }
};

#endif 
