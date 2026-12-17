/**
 *  @file   src/TrackShowerId/LArNDThreeDLinearFitFeatureTool.cc
 *
 *  @brief  Implementation of the ND 3D linear fit feature tool class
 *
 *  $Log: $
 */

#include "Pandora/AlgorithmHeaders.h"
#include "Pandora/StatusCodes.h"

#include "TrackShowerId/LArNDThreeDLinearFitFeatureTool.h"
#include "LArThreeDGeometryHelper.h"

#include "larpandoracontent/LArHelpers/LArGeometryHelper.h"
#include "larpandoracontent/LArHelpers/LArClusterHelper.h"
#include "larpandoracontent/LArHelpers/LArPfoHelper.h"

#include "larpandoracontent/LArObjects/LArThreeDSlidingFitResult.h"

#include <algorithm>
#include <cmath>
#include <limits>
#include <numeric>

using namespace pandora;

namespace lar_content
{

LArNDThreeDLinearFitFeatureTool::LArNDThreeDLinearFitFeatureTool() :
    m_slidingLinearFitWindow(3),
    m_slidingLinearFitWindowLarge(10000)
{
}

//------------------------------------------------------------------------------------------------------------------------------------------

void LArNDThreeDLinearFitFeatureTool::Run(
    LArMvaHelper::MvaFeatureVector &featureVector, const Algorithm *const pAlgorithm, const pandora::ParticleFlowObject *const pInputPfo)
{
    if (PandoraContentApi::GetSettings(*pAlgorithm)->ShouldDisplayAlgorithmInfo())
        std::cout << "----> Running Algorithm Tool: " << this->GetInstanceName() << ", " << this->GetType() << std::endl;

    ClusterList clusterList;
    LArPfoHelper::GetThreeDClusterList(pInputPfo, clusterList);
    float diffWithStraightLineMean(0.f), maxFitGapLength(0.f), rmsSlidingLinearFit(0.f);
    LArMvaHelper::MvaFeature length, diff, gap, rms;
    unsigned int nClustersUsed(0);

    for (const Cluster *const pCluster : clusterList)
    {
        float straightLineLengthLargeCluster(-1.f), diffWithStraightLineMeanCluster(-1.f), maxFitGapLengthCluster(-1.f),
            rmsSlidingLinearFitCluster(-1.f);

        this->CalculateVariablesSlidingLinearFit3D(
            pCluster, straightLineLengthLargeCluster, diffWithStraightLineMeanCluster, maxFitGapLengthCluster, rmsSlidingLinearFitCluster);

        if (straightLineLengthLargeCluster > std::numeric_limits<float>::epsilon())
        {
            diffWithStraightLineMeanCluster /= straightLineLengthLargeCluster;
            maxFitGapLengthCluster /= straightLineLengthLargeCluster;
            rmsSlidingLinearFitCluster /= straightLineLengthLargeCluster;

            diffWithStraightLineMean += diffWithStraightLineMeanCluster;
            maxFitGapLength += maxFitGapLengthCluster;
            rmsSlidingLinearFit += rmsSlidingLinearFitCluster;

            ++nClustersUsed;
        }
    }

    if (nClustersUsed > 0)
    {
        const float nClusters(static_cast<float>(nClustersUsed));
        length = std::sqrt(LArPfoHelper::GetThreeDLengthSquared(pInputPfo));
        diff = diffWithStraightLineMean / nClusters;
        gap = maxFitGapLength / nClusters;
        rms = rmsSlidingLinearFit / nClusters;
    }

    featureVector.push_back(length);
    featureVector.push_back(diff);
    featureVector.push_back(gap);
    featureVector.push_back(rms);
}

//------------------------------------------------------------------------------------------------------------------------------------------

void LArNDThreeDLinearFitFeatureTool::Run(LArMvaHelper::MvaFeatureMap &featureMap, StringVector &featureOrder,
    const std::string &featureToolName, const pandora::Algorithm *const pAlgorithm, const pandora::ParticleFlowObject *const pInputPfo)
{
    LArMvaHelper::MvaFeatureVector toolFeatureVec;
    this->Run(toolFeatureVec, pAlgorithm, pInputPfo);

    if (featureMap.find(featureToolName + "_Length") != featureMap.end() ||
        featureMap.find(featureToolName + "_DiffStraightLineMean") != featureMap.end() ||
        featureMap.find(featureToolName + "_MaxFitGapLength") != featureMap.end() ||
        featureMap.find(featureToolName + "_SlidingLinearFitRMS") != featureMap.end())
    {
        std::cout << "Already wrote this feature into map! Not writing again." << std::endl;
        throw pandora::StatusCodeException(pandora::STATUS_CODE_INVALID_PARAMETER);
    }

    featureOrder.push_back(featureToolName + "_Length");
    featureOrder.push_back(featureToolName + "_DiffStraightLineMean");
    featureOrder.push_back(featureToolName + "_MaxFitGapLength");
    featureOrder.push_back(featureToolName + "_SlidingLinearFitRMS");

    featureMap[featureToolName + "_Length"] = toolFeatureVec[0];
    featureMap[featureToolName + "_DiffStraightLineMean"] = toolFeatureVec[1];
    featureMap[featureToolName + "_MaxFitGapLength"] = toolFeatureVec[2];
    featureMap[featureToolName + "_SlidingLinearFitRMS"] = toolFeatureVec[3];
}

//------------------------------------------------------------------------------------------------------------------------------------------

void LArNDThreeDLinearFitFeatureTool::CalculateVariablesSlidingLinearFit3D(const pandora::Cluster *const pCluster, 
    float &straightLineLengthLarge, float &diffWithStraightLineMean, float &maxFitGapLength, float &rmsSlidingLinearFit) const
{
    try
    {
        const float layerPitch{ LArGeometryHelper::GetWireZPitch( this->GetPandora() )};
        const ThreeDSlidingFitResult fit(pCluster, m_slidingLinearFitWindow, layerPitch);
        const ThreeDSlidingFitResult fitLarge(pCluster, m_slidingLinearFitWindowLarge, layerPitch);

        const HitType hitType{ LArClusterHelper::GetClusterHitType(pCluster) };

        // ThreeDSlidingFitResult produces two 2D sliding fits on two different perpendicular planes
        const LayerFitResultMap &map1( fit.GetFirstFitResult().GetLayerFitResultMap()  );
        const LayerFitResultMap &map2( fit.GetSecondFitResult().GetLayerFitResultMap() );

        const LayerFitResultMap &mapLarge1( fitLarge.GetFirstFitResult().GetLayerFitResultMap()  );
        const LayerFitResultMap &mapLarge2( fitLarge.GetSecondFitResult().GetLayerFitResultMap() );

        straightLineLengthLarge = (fitLarge.GetGlobalMaxLayerPosition() - fitLarge.GetGlobalMinLayerPosition()).GetMagnitude();
        rmsSlidingLinearFit = 0.f;

        FloatVector diffWithStraightLineVector;
        CartesianVector previousFitPosition( fit.GetGlobalMinLayerPosition() );

        for( const auto &[layer, fitResult1] : map1 )
        {
            const auto iter2 = map2.find(layer);
            const auto iterLarge1 = mapLarge1.find(layer);
            const auto iterLarge2 = mapLarge2.find(layer);

            if( (iter2 == map2.end()) || (iterLarge1 == mapLarge1.end()) || (iterLarge2 == mapLarge2.end()) )
                continue;

            const LayerFitResult &fitResult2( iter2->second );
            rmsSlidingLinearFit += std::sqrt( fitResult1.GetRms()*fitResult1.GetRms() + fitResult2.GetRms()*fitResult2.GetRms() );

            const LayerFitResult &fitLargeResult1( iterLarge1->second );
            const LayerFitResult &fitLargeResult2( iterLarge2->second );

            const double dT1( fitResult1.GetFitT() - fitLargeResult1.GetFitT() );
            const double dT2( fitResult2.GetFitT() - fitLargeResult2.GetFitT() );
            diffWithStraightLineVector.push_back( static_cast<float>( std::sqrt( dT1*dT1 + dT2*dT2 )));

            CartesianVector thisFitPosition(0.f, 0.f, 0.f);
            fit.GetGlobalFitPosition( fitResult1.GetL(), thisFitPosition );
            const float distLength{ (thisFitPosition - previousFitPosition).GetMagnitude() };
            const float deadLength{ lar_nd_reco::LArThreeDGeometryHelper::CalculateGapPathLength(
                    this->GetPandora(), previousFitPosition, thisFitPosition, hitType) };
            maxFitGapLength = std::max( maxFitGapLength, distLength - deadLength );

            previousFitPosition = thisFitPosition;
        }

        if (diffWithStraightLineVector.empty())
            throw StatusCodeException(STATUS_CODE_FAILURE);

        diffWithStraightLineMean = std::accumulate(diffWithStraightLineVector.begin(), 
            diffWithStraightLineVector.end(), 0.f)/diffWithStraightLineVector.size();
    }
    catch (const StatusCodeException &)
    {
        straightLineLengthLarge = -1.f;
        diffWithStraightLineMean = -1.f;
        maxFitGapLength = -1.f;
        rmsSlidingLinearFit = -1.f;
    }
}

//------------------------------------------------------------------------------------------------------------------------------------------

StatusCode LArNDThreeDLinearFitFeatureTool::ReadSettings(const TiXmlHandle xmlHandle)
{
    PANDORA_RETURN_RESULT_IF_AND_IF(
        STATUS_CODE_SUCCESS, STATUS_CODE_NOT_FOUND, !=, XmlHelper::ReadValue(xmlHandle, "SlidingLinearFitWindow", m_slidingLinearFitWindow));

    PANDORA_RETURN_RESULT_IF_AND_IF(STATUS_CODE_SUCCESS, STATUS_CODE_NOT_FOUND, !=,
        XmlHelper::ReadValue(xmlHandle, "SlidingLinearFitWindowLarge", m_slidingLinearFitWindowLarge));

    return STATUS_CODE_SUCCESS;
}

} // namespace lar_content
