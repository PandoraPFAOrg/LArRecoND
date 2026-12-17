/**
 *  @file   include/TrackShowerId/LArNDThreeDLinearFitFeatureTool.h
 *
 *  @brief  Header file for the ND 3D linear fit feature tool class
 *
 *  $Log: $
 */
#ifndef LAR_ND_THREE_D_LINEAR_FIT_FEATURE_TOOL_H
#define LAR_ND_THREE_D_LINEAR_FIT_FEATURE_TOOL_H 1

#include "larpandoracontent/LArHelpers/LArMvaHelper.h"
#include "larpandoracontent/LArTrackShowerId/TrackShowerIdFeatureTool.h"

#include "Pandora/PandoraInternal.h"

#include <string>

namespace lar_content
{

/**
 *   @brief  LArNDThreeDLinearFitFeatureTool class for the calculation of variables related to a 3D sliding linear fit using 3D clusters
 */
class LArNDThreeDLinearFitFeatureTool : public PfoCharacterisationFeatureTool
{
public:
    /**
     *  @brief  Default constructor
     */
    LArNDThreeDLinearFitFeatureTool();

    void Run(LArMvaHelper::MvaFeatureVector &featureVector, const pandora::Algorithm *const pAlgorithm, const pandora::ParticleFlowObject *const pInputPfo);
    void Run(LArMvaHelper::MvaFeatureMap &featureMap, pandora::StringVector &featureOrder, const std::string &featureToolName,
        const pandora::Algorithm *const pAlgorithm, const pandora::ParticleFlowObject *const pInputPfo);

private:
    pandora::StatusCode ReadSettings(const pandora::TiXmlHandle xmlHandle);

    /**
     *  @brief  Calculation of several variables related to sliding linear fit
     *
     *  @param  pCluster the 3D cluster we are characterizing
     *  @param  straightLineLengthLarge to receive the length reported by the straight line fit
     *  @param  diffWithStraightLineMean to receive the mean difference with the straight line fit
     *  @param  maxFitGapLength to receive the max fit gap length, excluding the length inside detector gaps
     *  @param  rmsSlidingLinearFit to receive the summed RMS of the sliding linear fit
     */
    void CalculateVariablesSlidingLinearFit3D(const pandora::Cluster *const pCluster, float &straightLineLengthLarge,
        float &diffWithStraightLineMean, float &maxFitGapLength, float &rmsSlidingLinearFit) const;

    unsigned int m_slidingLinearFitWindow;      ///< The sliding linear fit window
    unsigned int m_slidingLinearFitWindowLarge; ///< The sliding linear fit window - should be large, providing a simple linear fit
};

} // namespace lar_content

#endif // #ifndef LAR_ND_THREE_D_LINEAR_FIT_FEATURE_TOOL_H
