/**
 *  @file   include/ReleaseMCRelationshipsAlgorithm.h
 *
 *  @brief  Header file for the class to release the MC relationship bookkeeping held by a Pandora instance.
 *
 *  $Log: $
 */
#ifndef LAR_RELEASE_MC_RELATIONSHIPS_ALGORITHM_H
#define LAR_RELEASE_MC_RELATIONSHIPS_ALGORITHM_H 1

#include "Pandora/Algorithm.h"

namespace lar_content
{

/**
 *  @brief  ReleaseMCRelationshipsAlgorithm class
 *
 *          Remove all MC relationships from the current Pandora instance. This enables memory to be freed once a worker is finished.
 */
class ReleaseMCRelationshipsAlgorithm : public pandora::Algorithm
{
private:
    pandora::StatusCode Run();
    pandora::StatusCode ReadSettings(const pandora::TiXmlHandle xmlHandle);
};

} // namespace lar_content

#endif // #ifndef LAR_RELEASE_MC_RELATIONSHIPS_ALGORITHM_H
