/**
 *  @file   src/ReleaseMCRelationshipsAlgorithm.cc
 *
 *  @brief  Implementation of the algorithm that releases MC relationship bookkeeping.
 *
 *  $Log: $
 */

#include "Pandora/AlgorithmHeaders.h"

#include "ReleaseMCRelationshipsAlgorithm.h"

using namespace pandora;

namespace lar_content
{

StatusCode ReleaseMCRelationshipsAlgorithm::Run()
{
    PANDORA_RETURN_RESULT_IF(STATUS_CODE_SUCCESS, !=, PandoraContentApi::RemoveAllMCParticleRelationships(*this));

    return STATUS_CODE_SUCCESS;
}

//------------------------------------------------------------------------------------------------------------------------------------------

StatusCode ReleaseMCRelationshipsAlgorithm::ReadSettings(const TiXmlHandle /*xmlHandle*/)
{
    return STATUS_CODE_SUCCESS;
}

} // namespace lar_content
