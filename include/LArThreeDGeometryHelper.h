/**
 *  @file   include/LArThreeDGeometryHelper.h
 *
 *  @brief  Header file for the 3D geometry helper.
 *
 *  $Log: $
 */
#ifndef LAR_THREE_D_GEOMETRY_HELPER_H
#define LAR_THREE_D_GEOMETRY_HELPER_H 1

#include "Objects/CartesianVector.h"

#include "Pandora/PandoraEnumeratedTypes.h"

// Light forward declaration
namespace pandora { class Pandora; }

namespace lar_nd_reco
{

/**
 *  @brief  LArThreeDGeometryHelper class
 */
class LArThreeDGeometryHelper
{
public:
    /**
   *  @brief  Default constructor
   */
    LArThreeDGeometryHelper();

    /**
     * @brief Calculate the length of the straight segment between two 3D positions that lies within a 3D gap
     *
     * @param pandora the pandora instance
     * @param startPoint the start position
     * @param endPoint the end position
     * @param hitType the hitType
     */
    static float CalculateGapPathLength(const pandora::Pandora &pandora, const pandora::CartesianVector& startPoint,
            const pandora::CartesianVector& endPoint, const pandora::HitType hitType);

};

//------------------------------------------------------------------------------------------------------------------------------------------

} // namespace lar_nd_reco

#endif // #ifndef LAR_THREE_D_GEOMETRY_HELPER_H
